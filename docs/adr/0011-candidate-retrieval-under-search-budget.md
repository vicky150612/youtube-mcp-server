# ADR-0011: Candidate retrieval within the search budget

- **Status:** Proposed (records the limits merged in PR #42 to #46; resolves OD-09; needs team acceptance)
- **Date:** 2026-12-02
- **Deciders:** to be confirmed in review
- **Requirements:** NFR-02.1, NFR-02.2, FR-01, FR-02, FR-03, FR-05, OD-09
- **Issues/PRs:** #9 to #13; PR #42 to #46

## Context

`search.list` has its own bucket of 100 calls a day, and each page is a call
([[brain/resources/youtube-api/quota-buckets]]). Search returns IDs only, so
every candidate set needs follow-up `videos.list` or `channels.list` batches
of up to 50 ([[brain/resources/youtube-api/similarity-metadata-fields]],
[[brain/resources/youtube-api/api-methods]]). At one search per page, a single
heavy tool call could use a large share of the day's 100 searches.

## Options considered

1. **Unbounded search per request.** Better recall, but a few calls exhaust
   the daily bucket.
2. **At most two search pages per tool invocation, 50 results per page, then
   batched metadata reads.** A fixed worst case per tool (2 search calls and a
   few general units) that the pre-check can verify.

## Decision

Option 2. `QuotaManager.tool_scope()` enforces a shared cap of two
`search.list` pages across all provider calls in one tool invocation.

- Similarity builds at most two queries: title and tag keywords, then channel
  title plus keywords.
- Each query returns up to 50 results; at most 100 candidates are kept.
- Metadata is fetched in batches of 50. Public metadata is cached for 24 hours
  ([ADR-0003](0003-quota-and-cache.md)).

## Consequences

- At most about 50 heavy tool calls a day per project, which is enough for
  development and the demo. Fixtures cover CI.
- Recall is limited to the top 100 search results. Ranking quality depends on
  the query built from the source metadata.

## Sources

- [[brain/resources/youtube-api/quota-buckets]]
- [[brain/resources/youtube-api/similarity-metadata-fields]]
- [[brain/resources/youtube-api/api-methods]]
