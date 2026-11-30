# MCP & Provider Research

- **Date:** 2026-11-30 · Research by web search on 2026-11-30. **Verified** = confirmed on an official vendor page in this session. **Reported** = third-party source, not confirmed. **Assumed** = our reasoning. Re-check prices before any purchase (AGENTS.md §4).
- No accounts were created, nothing was bought, no scraping was run.

## 1. Key question: where does MCP belong?

MCP is a protocol for an *LLM client* to call tools. Our lead pipeline is a scheduled batch job with no LLM in the loop. Putting an LLM + MCP between a scheduler and a scraper adds cost, nondeterminism and a prompt-injection surface without benefit.

**Recommendation:** MCP = **dev-time research and actor discovery** (Claude Code). **Production = direct REST APIs** called from n8n (as ADR-0014 already does for Apify). A custom MCP server is *not* recommended now.

## 2. Solutions

### Apify (+ Apify MCP)
- **Verified** ([docs.apify.com/platform/integrations/mcp](https://docs.apify.com/platform/integrations/mcp), [github.com/apify/apify-mcp-server](https://github.com/apify/apify-mcp-server)): hosted server `mcp.apify.com`, Streamable HTTP (SSE removed 2026-04-01); tools `search-actors`, `fetch-actor-details`, docs search usable without account; running actors needs API token; local stdio via `@apify/actors-mcp-server`; `tools` URL param selects tools.
- **Platforms:** community actors exist for StepStone, stellenanzeigen.de, Indeed, LinkedIn Jobs, Arbeitsagentur (many). kimeta: none found (ADR-0014). Quality varies per actor author → **maintenance risk**: actor can break or vanish.
- **Measured** (ADR-0014): stellenanzeigen.de 17 leads w/ phone per 100 ads at ~4.41 $/100 leads; StepStone 6.7 at ~0.60 $.
- **n8n:** HTTP Request to `run-sync-get-dataset-items` (already used). **Python:** `apify-client`.
- **ToS:** Apify is the operator; the *target site's* ToS still applies. StepStone/Indeed/LinkedIn ToS generally prohibit automated collection (**assumed**, owner/legal to confirm). GDPR: contact names/phones in ads are personal data → we are controller.
- **Fit:** production (via REST) ✅ already chosen; MCP for dev-time actor discovery ✅.

### Firecrawl
- **Verified:** Free plan 1,000 credits/month on [firecrawl.dev/pricing](https://www.firecrawl.dev/pricing). **Reported:** paid tiers ~16–599 $/month; MIT-licensed MCP server.
- Generic page → markdown/JSON extraction. Good for **company career pages** (scrape + LLM extract schema). Not a job-board source.
- **Fit:** later, career-page adapter; dev-time MCP for exploring pages.

### Playwright MCP
- Microsoft's open-source browser-automation MCP (**assumed** from general knowledge, not re-verified this session). Free, local, interactive.
- **Fit:** dev-time only (inspect page structure, debug selectors). Not production: no proxies, fragile, ToS exposure.

### Bright Data
- **Reported** ([brightdata.com/pricing/mcp-server](https://brightdata.com/pricing/mcp-server), [docs.brightdata.com MCP](https://docs.brightdata.com/products/mcp-server/overview.md)): MCP free up to 5,000 requests/month; paid datasets/APIs (incl. LinkedIn/Indeed datasets) sales-led.
- Strong unblocking; enterprise contracts; higher cost; same ToS questions.
- **Fit:** fallback only if Apify actors fail repeatedly. Not now.

### Tavily
- **Reported** ([docs.tavily.com api-credits](https://docs.tavily.com/documentation/api-credits.md)): 1,000 free credits/month; search 1–2 credits.
- Web search API for agents. Useful for **enrichment** (find career page URL / company website), not for job lists.
- **Fit:** optional enrichment step; dev-time research.

### Official job platform APIs / authorised data
- **Indeed Job Sync API** ([docs.indeed.com/job-sync-api](https://docs.indeed.com/job-sync-api)): **verified** to be for ATS partners *posting* jobs — not for reading others' jobs. ❌ as source.
- **StepStone:** no public read API found (**unverified**); partner APIs are for posting.
- **LinkedIn Jobs:** no public read API; scraping against User Agreement (**assumed**, well known). ❌ recommended not to use.
- **Bundesagentur für Arbeit Jobsuche:** community-documented REST endpoint ([github.com/bundesAPI/jobsuche-api](https://github.com/bundesAPI/jobsuche-api)) with a public client key; official status unclear (**unverified**). Public-sector origin, broad coverage, includes employer name; contact data limited. **Candidate for a low-risk additional source** — owner/legal check.
- **Indeed Hiring Lab CSV:** CC BY 4.0, verified in ADR-0014 — use for sector signal only.

### Custom MCP server
- Would wrap our adapters for Claude/agents. Only useful if humans want ad-hoc "find leads" in a chat client. **Not now** (YAGNI). Revisit after Phase 3.

## 3. Platform coverage (sources from the brief)

| Source | Recommended access | Status |
| --- | --- | --- |
| stellenanzeigen.de | Apify actor (approved) | owner-approved main source |
| StepStone | Apify actor (approved) | approved supplement; ToS risk noted |
| Indeed | Apify actor | **approved 2026-11-30 (D2)**, ToS risk accepted by owner |
| meinestadt.de | Apify actor | dropped by owner (low yield); keep adapter optional |
| kimeta.de | none (no actor); Firecrawl/custom | dropped |
| LinkedIn Jobs | — | **do not use** (ToS, account risk) |
| Company career pages | Firecrawl (or plain fetch + JSON-LD `JobPosting`) | Phase 3, enrichment/verification |
| Arbeitsagentur | REST endpoint | proposed, owner/legal decision |

## 4. GDPR notes (all sources)
- Store only business contact data from the ad itself (ADR-0014 F1), source URL and timestamp (Art. 5(1)(c), (2) accountability).
- Art. 14 information duty applies when data is not collected from the person → provide info at first contact / in mail footer (**owner/legal**).
- Retention: delete non-converted leads after a defined period (proposal: 6 months, owner decision).
