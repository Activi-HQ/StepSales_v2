# Provider Comparison

Date 2026-11-30. Prices: **V** verified on vendor page this session, **R** reported by third parties, **?** unknown. See [MCP_RESEARCH.md](MCP_RESEARCH.md) for sources.

| Criterion | Apify (REST) | Firecrawl | Playwright MCP | Bright Data | Tavily | BA Jobsuche API | Custom MCP |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Main use | job-board lists | career pages | dev debugging | unblocking / datasets | enrichment search | public job board | chat access |
| Platforms | StepStone, stellenanzeigen, Indeed, meinestadt… | any URL | any URL | most incl. LinkedIn | web search | arbeitsagentur.de | ours |
| Data quality | per-actor, varies | good markdown/JSON | n/a | high | snippets | structured | = adapters |
| Pricing | pay-per-result, measured ≈0.6–4.4 $/100 leads | free 1k credits/mo **V**; paid ~16 $+ **R** | free | free 5k req/mo MCP **R**; paid sales-led | 1k credits/mo free **R** | free **?** | dev time |
| Rate limits | per plan/actor | per plan | local | per plan | per plan | unknown | – |
| Auth | API token | API key | none | API key | API key | public client id **?** | – |
| MCP | yes (hosted) | yes | yes | yes | yes | no | – |
| n8n | HTTP Request ✅ (in use) | HTTP Request / node | ❌ | HTTP Request | node/HTTP | HTTP Request | – |
| Python | `apify-client` | SDK | lib | SDK | SDK | `requests` | – |
| Maintenance | actor breakage risk (med) | low | high | low | low | endpoint change risk | high |
| ToS risk | inherits target site | site-dependent | site-dependent | inherits target | low | low–med **?** | – |
| GDPR | we are controller | same | same | same + vendor DPA | low (company data) | same | – |
| Prod / dev | **prod** + dev (MCP) | prod (Phase 3) + dev | **dev only** | fallback | optional prod + dev | candidate prod | not now |

## Recommendation

1. **Keep Apify via REST from n8n** as the only acquisition provider for the pilot (already approved, measured, cheap).
2. **Dev-time MCP set** for Claude Code: Apify MCP (discovery tools only, no token needed), Playwright MCP, Firecrawl MCP free tier. Configure in a local, non-committed MCP config.
3. **Phase 3 candidates** (owner decision): Arbeitsagentur source, Firecrawl career-page verification, Tavily website lookup.
4. **Reject for now:** LinkedIn scraping, Bright Data, custom MCP server, official Indeed/StepStone APIs (posting-only).
