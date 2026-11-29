---
title: YouTube metadata fields for FR-01/FR-02 similarity
created: 2026-11-29
source: "https://developers.google.com/youtube/data/reference/rest/v3/videos (saved copy, accessed 2026-11-29); https://developers.google.com/youtube/data/reference/rest/v3/channels (saved copy, accessed 2026-11-29); https://developers.google.com/youtube/data/reference/rest/v3/channels/list (saved copy, accessed 2026-11-29); https://developers.google.com/youtube/data/reference/rest/v3/search/list (saved copy, accessed 2026-11-29); YT-MCP-SRS.pdf v1.0 (FR-01.1-01.3, FR-01.6, FR-02.1-02.2, FR-02.4, §3.3, §5.4 NFR-06.2, §6.3); provider code in src/youtube_mcp/ as of 2026-11-29"
requirements: [FR-01, FR-02, NFR-06.2]
issues: [9, 10]
author: ChadDadChag
---

# Summary

This note maps each SRS §6.3 similarity feature to the YouTube Data API field
that supplies it and says whether that field can be missing or hidden. It also
records the accepted input forms, the language rule, and the "hidden statistics
are unknown, not zero" rule.

It does not repeat the scoring weights or the renormalisation formula; see
[[brain/resources/algorithms/metadata-similarity-scoring]]. It also does not
repeat the general guidance on `part`/`fields` and 50-ID batching; see
[[brain/resources/youtube-api/api-methods]].

# Key findings

## Source-grounded findings

**Inputs (SRS FR-01.1, FR-02.1, §6.3 Integrity)**
- FR-01.1: accept watch URLs, youtu.be URLs, Shorts URLs, or a bare
  11-character ID, and normalise the input to a video ID.
- FR-02.1: resolve a channel URL, @handle or ID to a single channel ID.
- §6.3 Integrity: inputs are validated as 11-character IDs, UC-prefixed
  channel IDs and the supported URL forms.
- FR-01 stimulus/response (§4.1.2): malformed input gives a typed validation
  error and makes no API call.

**Handle and ID lookup (`channels.list`)**
- Exactly one filter parameter must be given. The options include `forHandle`,
  `forUsername`, `id` and `mine`.
- `forHandle` accepts a handle with or without the leading `@`; the page's
  example is `GoogleDevelopers` or `@GoogleDevelopers`.
- `id` takes a comma-separated list of channel IDs.
- One call costs 1 quota unit. `maxResults` accepts 0 to 50, with a default
  of 5.

**Candidate search (`search.list`)**
- One call costs 1 unit in the separate Search Queries bucket, which allows
  100 calls a day.
- `type` takes a comma-separated list of `channel`, `playlist` and `video`.
  The default is `video,channel,playlist`.
- `maxResults` accepts 0 to 50, with a default of 5. The API may return fewer
  items than requested.
- `pageToken` selects a page, and `nextPageToken` / `prevPageToken` point to
  the neighbouring pages.
- SRS §3.3 allows at most two `search.list` pages per tool call.
- FR-01.3: video candidates come from a search built from the source's title
  keywords, tags and channel. FR-02.3: channel candidates come from provider
  search.

**Video fields (Videos resource page)**
- `snippet.title`: at most 100 characters.
- `snippet.description`: at most 5000 bytes.
- `snippet.tags[]`: a list of keyword tags. Tags may contain spaces, and the
  whole list is limited to 500 characters.
- `snippet.categoryId`: the YouTube video category associated with the video.
- `snippet.channelId`: the ID of the channel the video was uploaded to.
- `snippet.defaultLanguage`: the language of the title and description text.
- `snippet.defaultAudioLanguage`: the language spoken in the video's default
  audio track.
- `contentDetails.duration`: an ISO 8601 duration such as `PT15M33S`; videos
  of a day or longer use `P#DT#H#M#S`. The value may differ slightly (for
  example, by 1 second) from the actual playback duration.
- `statistics.dislikeCount` was made private as of December 13, 2021. It is
  included only when the video owner authenticated the request.
  `statistics.favoriteCount` is deprecated and always 0.

**Channel fields (Channels resource page)**
- `snippet.title` is the channel's title. `snippet.description` is at most
  1000 characters.
- `snippet.customUrl` is the channel's custom URL. The page refers to the
  YouTube Help Center for the eligibility requirements to get one.
- `brandingSettings.channel.keywords` is "a space-separated list of strings".
  Keywords "might be truncated" if they exceed 500 characters in total or
  contain unescaped quotation marks.
- `topicDetails.topicCategories[]` is "a list of Wikipedia URLs" describing the
  channel's content. `topicDetails.topicIds[]` is deprecated.
- `statistics.subscriberCount` is rounded down to three significant figures.
  `statistics.hiddenSubscriberCount` is a boolean that says whether the
  subscriber count is publicly visible.
- `statistics.videoCount` counts public videos only, even for the owner.
- `contentDetails.relatedPlaylists.uploads` is the ID of the playlist holding
  the channel's uploaded videos.

**SRS data rules (§6.3, §3.3, NFR-06.2)**
- Video: video_id, title, tags (may be empty), channel_id and availability are
  required. Description, duration, category, BCP-47 language and publication
  time are optional. Metadata text is untrusted.
- Channel: channel_id and title are required. Description, handle, topics,
  keywords, counts and the uploads-playlist ID are optional. "Hidden
  statistics are unknown, not zero."
- Language rule: language comes from `defaultAudioLanguage`, then
  `defaultLanguage` (primary subtag), and is never inferred from text.
- FR-01.6: a source video with no tags or description is still scored on its
  remaining fields. FR-02.4: missing channel metadata gives either a result or
  a clear "insufficient metadata" error.
- NFR-06.2: API errors map to typed, user-readable errors, and missing
  optional metadata degrades gracefully.
- §3.3: API responses are converted into internal Video and Channel models,
  not returned as raw JSON.

## Feature-to-field table

The "May be missing?" column follows the SRS §6.3 required/optional lists and
the Google page notes cited above. "Handling" follows the SRS where it says
something and is otherwise marked as interpretation.

| Similarity feature | API resource / part / field | May be missing? | Handling |
|---|---|---|---|
| Video title | `videos` / `snippet` / `title` | No (required in §6.3) | Weighted Jaccard on normalised tokens |
| Video description | `videos` / `snippet` / `description` | Yes (optional in §6.3) | Omit and renormalise if absent (§6.3, FR-01.6) |
| Video tags | `videos` / `snippet` / `tags[]` | Yes ("may be empty" in §6.3) | Omit and renormalise if empty (FR-01.6) |
| Video category | `videos` / `snippet` / `categoryId` | Yes (optional in §6.3) | Exact match; omit if absent |
| Video channel | `videos` / `snippet` / `channelId` | No (required in §6.3) | Exact match |
| Video language (filter, not a weighted feature) | `videos` / `snippet` / `defaultAudioLanguage`, then `defaultLanguage` | Yes (optional) | Primary subtag; never inferred from text (§6.3) |
| Video duration (output field, FR-01.5) | `videos` / `contentDetails` / `duration` | Yes (optional) | One tested parser; unparseable marks the video unusable for duration constraints (§6.3) |
| Channel title | `channels` / `snippet` / `title` | No (required in §6.3) | Weighted Jaccard |
| Channel description | `channels` / `snippet` / `description` | Yes (optional) | Omit and renormalise if absent |
| Channel keywords | `channels` / `brandingSettings` / `channel.keywords` | Yes (optional; may be truncated) | Split the space-separated string; omit if empty |
| Channel topics | `channels` / `topicDetails` / `topicCategories[]` | Yes (optional) | Wikipedia URLs; omit if empty |
| Channel recent uploads | `channels` / `contentDetails` / `relatedPlaylists.uploads`, then `playlistItems.list` and `videos.list` | Yes (uploads ID is optional) | Omit if no uploads are available (interpretation) |
| Channel subscriber count (profile statistic, FR-02.2) | `channels` / `statistics` / `subscriberCount`, `hiddenSubscriberCount` | Yes (hidden) | Unknown, not zero, when hidden (§6.3) |
| Channel handle (input resolution) | `channels.list?forHandle=` / `snippet.customUrl` | Yes (optional) | Resolve to a UC channel ID before scoring |

# Relevance to YouTube MCP

- These are the fields that `find_similar_videos` (FR-01, issue #9) and
  `find_similar_channels` (FR-02, issue #10) depend on. Knowing which ones can
  be absent tells the scoring code which features to omit and renormalise, and
  tells the tests which fixture cases to cover.
- NFR-06.2 ("missing optional metadata degrades gracefully") is the reliability
  requirement that the omit-and-renormalise rule serves.

# Decisions or implications

These points are interpretation, not source text.

- **Two-step candidate lookup.** A search result alone does not give the full
  metadata needed for scoring, and the provider requests only result IDs from
  `search.list`. Each candidate set therefore needs a follow-up `videos.list`
  or `channels.list` call. That adds to the read-quota cost of every FR-01 and
  FR-02 call.
- **Empty versus missing.** For scoring, an empty description, empty tag list
  or empty keyword string should be treated the same as an absent one, so that
  it triggers omission rather than a zero overlap score.
- **Hidden is not zero.** A hidden subscriber count must stay unknown. It must
  not be scored, compared or reported as 0.
- **Keyword parsing.** Google describes keywords as space-separated, and
  multi-word keywords can be quoted. Splitting on quotes before spaces keeps
  those phrases intact.
- **Topic URLs.** Topic values are Wikipedia URLs, so comparing them as whole
  values (exact set overlap) seems more meaningful than tokenising the URL
  text. This needs team agreement (see the open questions in
  [[brain/resources/algorithms/metadata-similarity-scoring]]).

# Related notes
- [[brain/resources/algorithms/metadata-similarity-scoring]]: weights,
  weighted Jaccard and renormalisation
- [[brain/resources/youtube-api/api-methods]]: `part`/`fields` and batching
- [[brain/resources/youtube-api/quota-buckets]]: the search bucket and the
  read-unit budget
- [[brain/projects/youtube-mcp/overview]]

# Open questions

**Provider gaps against the SRS** (from reading `src/youtube_mcp/` on
2026-11-29; the code was not changed)
- **Video URL normalisation.** FR-01.1 requires accepting watch, youtu.be and
  Shorts URLs. No code in `src/youtube_mcp/` parses these yet: `services/` and
  `mcp/` contain only `__init__.py`, and the architecture plan's
  `services/validation.py` does not exist. Channel URL and handle parsing do
  exist, in `LiveYouTubeProvider.resolve_channel`.
- **Empty description stored as `""`.** `_video` and `_channel` in
  `providers/live.py` use `snippet.get("description")`. An empty description
  is therefore stored as `""`, although the `Video` model docstring says
  unknown values are `None`, never `""`. The scoring code must treat both as
  missing, or the mapper should convert `""` to `None`.
- **Recent uploads not on the channel profile.** `Channel.recent_uploads`
  exists in `models/channel.py` but `_channel` never fills it. Recent uploads
  come from a separate `get_recent_uploads` call. That call checks quota for
  three `channels.list`-cost calls and makes a `channels.list`, a
  `playlistItems.list` and a `videos.list` request. It is not yet decided which
  service assembles the full channel profile, or how it is costed per
  candidate channel.
- **Handle mapping.** The model's `handle` field is set from
  `snippet.customUrl` only when the value starts with `@`. The Channels page
  describes `customUrl` only as "the channel's custom URL", so the handle may
  be `None` for many channels. This does not affect scoring.
- **Legacy usernames.** `resolve_channel` also accepts `/user/` URLs through
  `forUsername`. The SRS lists only URL, @handle and ID, so the team should
  confirm whether that extra form stays.
- **Language and duration (no gap found).** The video field list and mapper
  cover the language rule: `defaultAudioLanguage`, then `defaultLanguage`,
  reduced to the lower-cased primary subtag. Duration uses the single
  `parse_iso8601_duration` parser.

**Other questions**
- Should a channel whose topics, keywords and description are all missing get
  a title-only score, or the FR-02.4 "insufficient metadata" error? Where is
  that threshold?
- How many recent uploads should feed the channel profile? The cost depends on
  that number and on how many candidate channels are scored.
