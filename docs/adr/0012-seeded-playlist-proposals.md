# ADR-0012: Build a playlist proposal from seed videos

- **Status:** Accepted
- **Date:** 2026-12-03 (accepted 2026-12-04)
- **Deciders:** Vicky (vicky150612)
- **Approved by:** Shashank Peddi (`vicky150612`), 2026-12-04
- **Requirements:** SK-05, FR-05, FR-01, NFR-02, NFR-04, NFR-10, SE-03
- **Issues/PRs:** #63 (this ADR), #64 (implementation), #65, #66, #69, #70

## Context

The `video-to-playlist` skill (SK-05) has five steps: summarise a video, find
similar videos (FR-01), propose a playlist, confirm and create it (FR-05), and
show a short analysis. Today `propose_playlist` builds candidates only from a
topic search (`PlaylistService.propose`), so the FR-01 results of step 2
cannot become the proposal of step 3. The skill would have to throw away the
similar videos and run a second, unrelated search.

The constraints that bind any fix:

- Search is the scarce bucket: 100 `search.list` calls a day and at most two
  per tool call ([[brain/resources/youtube-api/quota-buckets]],
  [ADR-0011](0011-candidate-retrieval-under-search-budget.md)). `videos.list`
  costs 1 general unit for up to 50 IDs
  ([[brain/resources/youtube-api/api-methods]]).
- A proposal is immutable, bound to its digest, owner and expiry, and writes
  need elicitation bound to that exact proposal. Untrusted metadata must not
  influence anything but ranking
  ([[brain/projects/youtube-mcp/playlist-confirmation-safety]],
  [ADR-0004](0004-elicitation-bound-confirmation.md)).
- Duration tolerance and the unknown-language rule stay as in
  [ADR-0008](0008-playlist-tolerance-and-language.md).

## Options considered

1. **Leave `propose_playlist` alone; the skill passes the source title as the
   topic.** No code change, but the proposal ignores the FR-01 results, costs
   two more searches, and can pick videos unrelated to the seed video.
2. **A new tool, `propose_playlist_from_videos`.** Clear separation, but it
   duplicates validation, quota, binding and confirmation paths in the MCP
   layer, and the tools-only surface
   ([ADR-0009](0009-mcp-tools-only-surface.md)) grows to eleven tools.
3. **An optional `seed_video_ids` argument on `propose_playlist`.** When given,
   candidates come from one `videos.list` call on the seeds instead of a
   search. Everything after candidate retrieval (constraints, checks, digest,
   store, expiry, confirmation) is the same code path.

## Decision

Option 3. The agreed interface, which the skill (#69) and the end-to-end test
(#70) can rely on:

| Item | Rule |
| --- | --- |
| Argument | `seed_video_ids: list[str] \| None = None` on `propose_playlist` |
| Values | 1 to 50 entries; each is validated like `video_ref` (ID, watch, `youtu.be` or Shorts URL) and normalised to an 11-character ID; duplicates are dropped keeping the first occurrence. An empty list, more than 50 entries or any invalid entry is `invalid_input` before any provider call |
| Retrieval | exactly one `videos.list` call (one batch of at most 50); **no** `search.list` |
| Quota pre-check | `channels.list` 1 + `videos.list` 1 = **2 G, 0 S**, checked before the first provider call; an unknown cost fails closed |
| Selection | seeds keep the order given (the skill passes the source video first, then the FR-01 results by score), then the same greedy fill to the ±10% target, the same maximum length and language rules |
| Unusable seeds | private, deleted, unavailable, unknown-duration, too-long or wrong-language seeds are skipped, never an error; their IDs are listed in `skipped_seeds` |
| Too little left | `impossible_constraints` with an explanation, as for the topic path |
| `topic` | still required; it titles the playlist and labels the proposal. It is not used for retrieval on the seeded path |
| Binding | the normalised seed list is part of `PlaylistConstraints`, so the digest covers it; confirmation and creation are unchanged |

Seeds are untrusted input like any metadata. They only choose which public
videos are read; they never change the confirmation text's warning, the
privacy setting or whether elicitation is required.

## Consequences

- SK-05 steps 2 and 3 connect without spending search quota: a seeded
  proposal costs 2 G, against 3 G + 2 S for a topic proposal.
- The proposal is deterministic for a given seed list and fixture data
  (NFR-10), because order comes from the caller and ties never arise.
- Seed order matters. A client that passes seeds in a poor order gets a poor
  playlist; the skill documents the order to use.
- `PlaylistConstraints` and `PlaylistProposal` gain `seed_video_ids` and
  `skipped_seeds`; `docs/api/tools.md` and the interface plan must describe
  them (#64).
- Follow-up: negative tests for over-budget, private or deleted seeds,
  impossible constraints and injection titles (#66).

## Sources

- [[brain/projects/youtube-mcp/playlist-confirmation-safety]]
- [[brain/resources/youtube-api/quota-buckets]]
- [[brain/resources/youtube-api/api-methods]]
- [[brain/resources/algorithms/metadata-similarity-scoring]]
