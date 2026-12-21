# Lead Data Contract v1 (proposal)

Date 2026-11-30. All examples are **fictional** (`example.com`, `+49 30 0000…`).

## 1. RawPosting (adapter output)

| Field | Type | Req. | Note |
| --- | --- | --- | --- |
| source | enum `stellenanzeigen`, `stepstone`, `indeed` (approved, D2); `meinestadt`, `arbeitsagentur`, `careerpage` reserved | ✅ | |
| language | ISO 639-1, detected from title+text | ✅ | only `de` passes (D6) |
| source_posting_id | string | ✅ | id or URL hash |
| source_url | URL | ✅ | provenance |
| fetched_at | ISO 8601 | ✅ | |
| provider_run_id | string | ✅ | Apify run id |
| title | string | ✅ | |
| company_name | string | ✅ | as printed |
| location_city / postal_code | string | – | |
| published_at | date | – | |
| contact_name / contact_role | string | – | only from ad text |
| contact_phone | E.164 | – | only from ad text |
| contact_email | string | – | only from ad text |
| company_size_hint | string | – | e.g. StepStone size band |
| raw_ref | string | – | dataset item ref; raw text **not** stored in Airtable |

### 1a. TheirStack as provider (ADR-0030, 2026-12-10)

TheirStack is a second provider next to Apify. It does not add a `source` value.

| Topic | Rule |
| --- | --- |
| source | the portal the ad was found on (`indeed`, `stepstone`, `stellenanzeigen`), read from TheirStack `source_url`, else `url`. Unknown portal → `source_not_permitted`. LinkedIn ad → `linkedin_excluded`. Portal not allowed for the campaign → `fundort_not_allowed` |
| provider | `theirstack`, kept on the run (`Quell-Läufe.Provider`); never shown to the customer |
| source_posting_id | `ts-<TheirStack id>`; posting key `<portal>:ts-<id>` |
| provider_run_id | id of the n8n run that fetched the record |
| contact_name / contact_phone | only from the ad text, as before. `hiring_team` is stored (own field and raw record) and never used as a contact |
| company_website_domain | TheirStack `company_domain`; a company match key. `company_website_domain_source` = `theirstack` (ads: `website`) |
| company_size_hint | TheirStack `employee_count` as a number; a value below 10 counts as unknown, only a value above 249 excludes. Hints from other sources keep 10–249 |
| exclusions | `zu_viele_anzeigen` when `num_jobs_last_30_days` > 9; `personaldienstleister` when `is_recruiting_agency` |
| raw record | the complete TheirStack record is attached to the posting as a JSON file (`Stellenanzeigen.TheirStack Datensatz`). This replaces `raw_ref` for TheirStack postings |

Decided by the owner: source = portal, full use of company data, contact only from the ad, raw record and `hiring_team` stored, size rule. Proposed by Claude and built in PR #259: key format, which URL field names the portal, the two exclusions.

## 2. Company (canonical)

`company_key`, `name`, `legal_form`, `postal_code`, `city`, `website_domain?`, `size_band?` (+ source), `exclusion_flags[]`, `first_seen_at`, `last_seen_at`, `postings[]`.

## 3. Signals (derived, per company)

| Signal | Rule (v1) | Kind |
| --- | --- | --- |
| `active_recruiting` | ≥1 posting seen in last 14 days; with a Lead-Regel that sets `Anrufbar Tage nach Abruf` (#215, owner decision 2026-12-11) in that many days instead (1–90) | fact |
| `multiple_openings` | ≥2 distinct titles currently live | fact |
| `multi_platform` | same company on ≥2 sources | fact |
| `recurring` | same/similar title seen again after ≥30 days gap | fact (from our history) |
| `long_running` | posting live ≥30 days (from `published_at` or first_seen) | fact |
| `shortage_occupation` | title matches `berufsfilter.json` sector | fact (mapping) |
| `regional_board` | seen on meinestadt/regional board | fact |
| `career_page_direct` | posting on own career page | fact |
| `possible_reach_gap` | `long_running` AND only 1 source | **inference** – must be phrased as question, never as claim |

Each signal: `{id, value, evidence: [source_url, fetched_at], kind: fact|inference}`.

## 4. Eligibility (mandatory gate, independent of score)

```
eligible = has_phone_from_ad AND size_ok_or_unknown AND no_exclusion_flag
           AND not_in_dnc AND not_previously_objected AND active_recruiting
           AND source_permitted (sources.json) AND language == "de" AND data_age <= 30d
```
Since #216 a Lead-Regel replaces `data_age <= 30d` with its own „Anzeige Alter bis Tage“; since #215 a rule with `Anrufbar Tage nach Abruf` uses that value for `data_age` and for `active_recruiting`, and measures the ad's age on the day it was last seen.
`needs_review` instead of `eligible` (a human decides): company match unclear, legal form AG/SE/KGaA without size, an ad without a publication date under a rule with `Anrufbar Tage nach Abruf` and a minimum ad age (`ad_age_unknown`, #215), or the ad text itself states more than 249 employees (`size_in_ad_text_above_max`, #279; a text pattern, so never a block). Since #518 also: the company has the name key of a DNC entry but another known postal code (`dnc_same_name_other_plz`), or its phone number already belongs to a lead of another company (`phone_of_other_company`). `not_in_dnc` covers the company: a DNC lead or a DNC company blocks every company with the same record, real website domain, phone number or name key.

A human resolves `needs_review` (#288, ADR-0029 points 4 to 7): `Leads.Prüfung Entscheidung` = `freigegeben` makes the lead `eligible` for the reasons shown at the click (recorded in `Prüfung Gründe`); a reason that comes later sends it back to review. `abgelehnt` keeps it `blocked` (`review_rejected`). An approval never lifts a block.

Stored: `eligibility_status` (`eligible` / `blocked` / `needs_review`), `eligibility_reasons[]`, `legal_basis` (`uwg7_b2b_presumed_consent_job_ad`), `checked_at`, `rule_version`. Score never overrides eligibility.

## 5. Score (prioritization only)

v1 additive, documented, versioned (`score_version`): active 30, multiple_openings 15, multi_platform 15, long_running 15, shortage 15, contact name present 10. Max 100. Weights are assumptions → owner review.

## 6. Dispatch extension (backward compatible)

Optional in `docs/contracts/dispatch-metadata.md`:
```json
"strategy_id": "stepstone_v1",
"prompt_version": "2026-12-01.1",
"lead_context": {
  "signals": ["multiple_openings", "long_running"],
  "facts": [{"text": "2 offene Stellen auf StepStone", "source": "stepstone", "seen": "2026-11-28"}]
}
```
Missing → today's behaviour (`default` strategy).

## 7. Airtable mapping (proposal)
- New tables: **Companies**, **Postings**, **Source runs**.
- `Leads` new fields: `Company` (link), `Signale` (multi-select), `Strategie`, `Eligibility Status`, `Eligibility Gründe`, `Rechtsgrundlage`, `Geprüft am`, `Score Version`.
- `Quelle Portal`, `Anzeigen-Titel`, `Anzeigen-Datum` stay (= primary posting) for compatibility.
