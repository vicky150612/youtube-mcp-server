# ADR-0003: Quota ledger, pre-checks and public metadata cache

- **Status:** Accepted
- **Date:** 2026-11-28 (proposed), 2026-11-29 (accepted by all three members);
  library limits implemented 2026-12-02
- **Deciders:** Jithamanyu404, vicky150612, ChadDadChag
- **Requirements:** NFR-02.1, NFR-02.2, TQ-06, FR-03, FR-04, SRS 6.3 (retention)
- **Issues/PRs:** #18, #19; PR #26, #40, #41

## Context

The default allocation is 10,000 general units a day plus separate 100-call
buckets for `search.list` and `videos.insert`, resetting at midnight Pacific
([[brain/resources/youtube-api/quota-buckets]]). A workflow that would exceed
the budget must be rejected before any API call (TQ-06). The API terms limit
what may be stored and for how long
([[brain/resources/youtube-api/api-retention]]).

## Options considered

1. **Count calls after they happen.** Cannot reject a workflow before it
   starts, so it fails TQ-06.
2. **Service pre-check of the worst-case known cost, plus per-request
   reservation in a shared ledger.** Rejects early and stays correct when
   several local processes share one Google project.

## Decision

Option 2.

- Reserve each request atomically against a Pacific-day SQLite ledger
  (`BEGIN IMMEDIATE`) that keeps three counters: general, search and
  videos_insert.
- Reject operations with no known cost before dispatch (`unknown_cost`; fail
  closed).
- Before its first provider call, each service pre-checks the worst-case
  workflow cost, counting every cache lookup as a miss.
- `CachingProvider` keeps public metadata in memory for at most 24 hours.
  Authenticated library snapshots are never stored.
- Library reads are capped per source so their worst case is the known
  constant `LIBRARY_READ_COST = 58` general units: 200 likes, 200
  subscriptions, 20 playlists and 50 items per playlist. A capped read returns
  a snapshot with `Library.truncated = True`. The table is in the Interface
  Plan under "Library read limits".

## Consequences

- Over-budget or unknown-cost workflows make zero provider calls, which is
  tested with the fixture provider and a real `QuotaManager`.
- Very large libraries are analysed from a partial snapshot. The FR-04 report
  says so instead of failing.
- Pre-checks are pessimistic: a workflow may be refused even though cache hits
  would have made it fit.

## Sources

- [[brain/resources/youtube-api/quota-buckets]]
- [[brain/resources/youtube-api/api-retention]]
