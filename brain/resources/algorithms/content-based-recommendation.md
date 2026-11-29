---
title: Content-based recommendation for FR-03
created: 2026-11-29
source: "https://developers.google.com/machine-learning/recommendation/content-based/basics (saved copy, accessed 2026-11-29); https://developers.google.com/machine-learning/recommendation/content-based/summary (saved copy, accessed 2026-11-29); YT-MCP-SRS.pdf v1.0 (§2.7, §3.3, §4 intro, §4.3 FR-03.1-03.5, §5.4 NFR-10 and Explainability, §5.5 BR-02, §6.3 Retention); docs/architecture/Architecture_and_Interface_Plan.md (Library, Filters, RecommendationService, error table); provider code in src/youtube_mcp/ as of 2026-11-29"
requirements: [FR-03, BR-02, NFR-10]
issues: [11]
author: ChadDadChag
---

# Summary

FR-03 recommends videos using only the authorised user's own liked videos,
subscriptions and playlists. Content-based filtering fits this well. It
represents the user and each item in the same feature space and scores
candidates by similarity, without using data about other users.

The rest of this note covers:
- what the Google ML course says about the technique
- the SRS and architecture rules for FR-03
- a suggested pipeline: profile, candidates, shared scoring, exclusion,
  reasons
- gaps between the current code and what FR-03 needs

The scoring maths is in
[[brain/resources/algorithms/metadata-similarity-scoring]]. The metadata
fields and their missing cases are in
[[brain/resources/youtube-api/similarity-metadata-fields]].

# Key findings

## Source-grounded findings

**Content-based filtering (Google ML course, "Content-based filtering", basics
page)**
- Content-based filtering "uses item features to recommend other items similar
  to what the user likes", based on the user's previous actions or explicit
  feedback.
- Items are described by features. The page's example is a binary feature
  matrix of apps, with features such as category and publisher. The user is
  represented in the same feature space.
- User features can be explicit (chosen by the user) or implicit (derived from
  past actions, such as apps already installed).
- The system picks a similarity metric (the example is the dot product) and
  scores each candidate item with it. For binary vectors, the dot product
  counts the features active in both vectors.
- The recommendations are specific to the user, because the model "did not use
  any information about other users".

**Advantages and disadvantages (Google ML course, summary page)**
- Advantages:
  - It needs no data about other users, which makes it easier to scale to
    many users.
  - It can capture a user's specific interests and recommend niche items that
    few other users want.
- Disadvantages:
  - Item features are hand-engineered to some extent, so the technique needs a
    lot of domain knowledge. The model "can only be as good as the
    hand-engineered features".
  - It can only recommend from the user's existing interests. It has "limited
    ability to expand on the users' existing interests".

**FR-03 requirements (SRS §4.3)**
- FR-03.1 requires OAuth with the read-only scope. §3.3 lists
  `recommend_videos(n, filters)` as FR-03, not writing, with auth "OAuth
  read-only".
- FR-03.2: build the interest profile from liked videos, subscriptions and
  playlists only.
- FR-03.3: obtain candidates, score them against the profile, and exclude
  videos already in the library.
- FR-03.4: give each recommendation a reason, for example "similar to liked
  video X".
- FR-03.5 and BR-02 (§5.5): watch history is never used or promised. Liked
  videos, subscriptions and playlists are the only valid personal inputs.
- Stimulus/response (§4.3.2):
  - An authorised request returns ranked videos not already in the library,
    each with a library-based reason.
  - An empty library returns a defined "not enough data" result.
  - A missing or expired token returns an authorisation-required error with
    instructions.

**Shared rules (SRS §4 intro, §3.3, §5.4)**
- Results are sorted by descending score, each with a reason. `n` defaults to
  10 (range 1-50). There is no hard similarity threshold. Every request goes
  through the quota pre-check.
- §3.3 allows at most two `search.list` pages per tool call.
- NFR-10: identical input gives identical output. Explainability: each ranked
  result's reason is based on the metadata features that contributed to it.

**Library data (SRS §2.7, §6.3)**
- Liked videos are read from the likes playlist, which is preferred because it
  gives the time each video was added. The fallback is
  `videos.list?myRating=like`, which gives no like time.
- §6.3 Retention: user-library snapshots are not persisted.

**Architecture plan**
- `Library` holds `liked` (`LikedVideo`: video, `added_at`), `subscriptions`
  (channel ID, channel title, `subscribed_at`), `playlists` and
  `playlist_items` (playlist ID, video, `added_at`). It is "an in-memory
  snapshot only; it is never persisted or cached".
- `Filters` holds an optional `max_duration_s` and an optional `language`.
- `RecommendationService.recommend(n=10, filters=None) -> list[ScoredVideo]`
  uses the shared `score_video` from `services/similarity.py` and does not
  duplicate the scoring logic.
- The MCP tool `recommend_videos` returns
  `{video_id, title, channel, score, reason}`.
- The error table maps an empty library to `InsufficientDataError`
  (`not_enough_data`) and a missing or expired token to `AuthRequiredError`
  (`auth_required`). `CachingProvider` never caches `get_library`.

# Relevance to YouTube MCP

- This is the method for `recommend_videos` (FR-03, issue #11). It reuses the
  FR-01 scoring, so recommendations stay consistent with similar-video results
  and deterministic under NFR-10.
- The Google pages' disadvantages map directly onto this project:
  - The SRS §6.3 weights are the hand-engineered features, so recommendation
    quality depends on metadata quality.
  - Recommendations will stay close to what the user already likes. That is
    acceptable for FR-03, but the user guide should not promise discovery
    beyond the user's existing interests.

# Decisions or implications

These points are interpretation, not source text.

**Suggested pipeline**
1. **Authorise and read the library.** Call `provider.get_library()` under the
   read-only scope. A missing or expired token becomes `AuthRequiredError`
   with re-authorisation instructions. Keep the snapshot in memory for this
   call only.
2. **Check for enough data.** Count only usable library videos: liked videos
   and playlist items whose video is available. If there are none, and no
   subscriptions either, return `InsufficientDataError` (`not_enough_data`).
3. **Build the profile.** Use metadata from library videos only. Never infer
   or request watch history.
4. **Generate candidates.** Build at most two `search.list` queries, or one
   query with two pages, from the strongest profile terms, so the call stays
   within the SRS limit. Then fetch candidate metadata with `videos.list`.
5. **Score candidates.** Score each candidate with the shared `score_video`
   against library videos (see the profile question below).
6. **Exclude library videos (FR-03.3).** Remove any candidate whose ID matches
   a liked video or playlist item, and remove duplicates. Subscriptions are
   channels, not videos, so they do not exclude anything under FR-03.3.
7. **Apply filters.** Apply `Filters.max_duration_s` and `Filters.language`.
   Videos with unknown duration or language should not pass a filter that
   requires them. How unknown values arise is described in
   [[brain/resources/youtube-api/similarity-metadata-fields]]. The SRS sets
   "unknown language excluded" only as a playlist default; applying it to
   FR-03 filters is this note's suggestion.
8. **Rank and explain.** Sort by score descending using the agreed tie-break,
   then take the top `n`. Each reason names the library item that contributed
   most, for example "similar to liked video X: shared title terms ...; same
   category". That satisfies FR-03.4 and the Explainability rule.

**"Best match" scoring fits the reason requirement.** Scoring each candidate as
its maximum `score_video` against any library video gives a natural reason
("similar to liked video X") and needs no new scoring function. An aggregated
token profile would need a new profile-vs-video function outside the shared
scorer.

# Related notes
- [[brain/resources/algorithms/metadata-similarity-scoring]]: weights,
  weighted Jaccard, renormalisation, tie-breaking
- [[brain/resources/youtube-api/similarity-metadata-fields]]: which fields can
  be missing; language and duration rules
- [[brain/resources/youtube-api/api-methods]]: list methods, likes playlist
  vs `myRating=like`, batching
- [[brain/projects/youtube-mcp/engagement-analysis-data]]: the same `Library`
  snapshot used for FR-04
- [[docs/architecture/Architecture_and_Interface_Plan]]

# Open questions

**Profile design**
- **How is the profile built?** One option is aggregated tokens across all
  library videos, scored against each candidate. The other is the best match
  of a candidate to any single library video. Best match reuses `score_video`
  and gives clear reasons. Aggregation may favour broad interests, but needs a
  new function and a different reason format. The team needs to choose one.
- **How do subscriptions contribute without a video?** A subscription gives
  only a channel ID and title. Options:
  - Use the subscribed channel as a categorical signal that matches a
    candidate's channel.
  - Fetch recent uploads per subscribed channel and add them to the profile.
    This costs extra quota per channel.
  - Use subscriptions only as search seeds.

  Should a library with subscriptions but no liked videos or playlist items
  still count as "not enough data"?
- **Should sources be weighted differently?** Should a liked video count more
  than a playlist item, or a recent like more than an old one? The SRS does
  not say. Adding time-based weighting would also need care for the
  unknown-time fallback (`added_at=None`).

**Quota cost per call**
- Library reads are proportional to the library's size:
  - 1 `channels.list` for `mine`
  - one call per 50 likes
  - one call per 50 subscriptions
  - one call per 50 playlists
  - one call per 50 items in each playlist
  - one `videos.list` per 50 distinct video IDs

  Candidate generation then adds up to 2 search-bucket calls and one
  `videos.list` per 50 candidates. All general-bucket reads cost 1 unit each
  (SRS §3.3). How should the total be estimated for the quota pre-check before
  the size of the library is known?

**Gaps between the code and FR-03** (from reading `src/youtube_mcp/` on
2026-11-29; the code was not changed)
- **No FR-03 service or tool.** There is no `RecommendationService`, no
  `services/similarity.py` with `score_video`, and no `recommend_videos` MCP
  tool. `services/` and `mcp/` contain only `__init__.py`.
- **Library pre-check is too small.** `LiveYouTubeProvider.get_library` (in
  `providers/live.py`) pre-checks quota for four `channels.list`-cost calls.
  It then pages every library list without a limit (`_items` with
  `pages=None`) and fetches metadata for every library video. Each request
  reserves its own quota before it is sent, so the budget is not exceeded, but
  the upfront check does not cover the whole workflow. A large library could
  run out of quota partway through. That conflicts with the SRS intent that
  over-budget workflows make no provider calls.
- **Unavailable videos are placeholders.** `get_library` stands in a
  placeholder `Video(key, "Unavailable video", "", available=False)` for
  library videos it cannot fetch. The profile builder must skip
  `available=False` items, or the placeholder title becomes profile tokens.
  Those IDs should still be excluded from candidates.
- **Subscriptions carry little data.** A `Subscription` holds only
  `channel_id`, `channel_title` and `subscribed_at`, with no channel metadata
  or videos. Any richer use of subscriptions needs extra provider calls; see
  the subscriptions question above.
- **Fallback hides the like time.** When the provider falls back from the
  likes playlist to `myRating=like`, every `added_at` is `None`. Any recency
  weighting must handle that case.
- **No gap found:**
  - `Filters` exists in `models/video.py` and matches the architecture plan.
  - `InsufficientDataError` (`not_enough_data`) and `AuthRequiredError`
    (`auth_required`) exist in `errors.py`.
  - `CachingProvider.get_library` passes straight through without caching,
    which matches §6.3 Retention.
