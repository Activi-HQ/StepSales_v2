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

## 2. Company (canonical)

`company_key`, `name`, `legal_form`, `postal_code`, `city`, `website_domain?`, `size_band?` (+ source), `exclusion_flags[]`, `first_seen_at`, `last_seen_at`, `postings[]`.

## 3. Signals (derived, per company)

| Signal | Rule (v1) | Kind |
| --- | --- | --- |
| `active_recruiting` | ≥1 posting seen in last 14 days | fact |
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
