# ADR-0007: Engagement means distinct library items per source

- **Status:** Proposed (records the definition merged in PR #45; resolves the open part of OD-05; needs team acceptance)
- **Date:** 2026-12-02
- **Deciders:** to be confirmed in review
- **Requirements:** FR-04, AC-04.1 to AC-04.4, FR-03, OD-05, NFR-10
- **Issues/PRs:** #12; PR #45

## Context

The API gives no watch history, so "engagement" can only use liked videos,
subscriptions and playlists. Their timestamps differ: `videos.list?myRating=like`
has no like time, while `playlistItems` in the likes playlist carry the time
an item was added ([[brain/projects/youtube-mcp/engagement-analysis-data]]).
AC-04.3 requires an explicit unknown bucket instead of dropping items.

## Options considered

1. **A weighted engagement score** (for example like = 2, playlist add = 1).
   The weights would be arbitrary and hard to justify or test.
2. **Count distinct library items, keeping likes, subscriptions and playlist
   items as separate columns.** Transparent, verifiable by hand (AC-04.1), and
   uses only library data.

## Decision

Option 2, stated in the report's `definition` field (AC-04.4).

- Channels and categories are ranked by distinct items, with per-source counts.
- Trends use like time (from the likes playlist), playlist-add time or
  subscription time. Items without a reliable time go into an `unknown` bucket,
  which is shown in trends and left out of period summaries.
- Duration buckets match YouTube search: short under 4 minutes, medium 4 to
  20 minutes, long over 20 minutes, plus unknown.
- Period comparison reports per-metric differences between two inclusive date
  ranges; start after end is a validation error.
- If the library read was capped ([ADR-0003](0003-quota-and-cache.md)), the
  definition says the counts are a lower bound.

## Consequences

- Every number can be recomputed by hand from the fixture library. Tests do
  exactly that.
- Likes read via the `myRating` fallback have no timestamp, so they only appear
  in the unknown bucket.
- The report never implies watch behaviour.

## Sources

- [[brain/projects/youtube-mcp/engagement-analysis-data]]
- [[brain/resources/algorithms/content-based-recommendation]]
