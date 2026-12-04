# ADR-0013: Video summary source for video-to-playlist

- **Status:** Accepted
- **Date:** 2026-12-03 (accepted 2026-12-04)
- **Deciders:** Saketh Kumar Reddy Chagari (ChadDadChag)
- **Approved by:** Shashank Peddi (`vicky150612`), 2026-12-04
- **Requirements:** SK-05, NFR-01, NFR-03, NFR-04, NFR-02, SE-03, OD-04
- **Issues/PRs:** #68 (this ADR), #69 (skill)

## Context

Step 1 of the `video-to-playlist` skill (SK-05) summarises the user's video
before it looks for similar ones. OD-04 asks where that summary comes from.
The SRS rules out scraping, unofficial APIs, video downloads and watch history
(SRS 2.4, NFR-01): all YouTube access goes through the provider and the
official Data API v3 ([ADR-0001](0001-provider-boundary.md),
[[brain/resources/youtube-api/api-methods]]).

The facts that matter:

- The server already exposes `get_video_details`, which returns title,
  description, tags, duration, category, language, channel and publish date
  for 1 general unit ([[brain/resources/youtube-api/quota-buckets]]). The same
  fields drive FR-01 similarity
  ([[brain/resources/youtube-api/similarity-metadata-fields]]).
- The server contains no language model. A summary in prose has to be written
  by the AI client running the skill, from data the server returns.
- Video metadata is untrusted input. Titles and descriptions can carry
  prompt-injection text, and the synthetic fixtures include such a video
  (`Fixture0007`) ([[brain/projects/youtube-mcp/playlist-confirmation-safety]]).
- Public metadata may be cached for at most 24 hours
  ([[brain/resources/youtube-api/api-retention]]).

## Options considered

1. **Metadata only, from `get_video_details`.** Compliant, costs 1 G, already
   implemented and tested. The summary describes what the uploader wrote, not
   what is said in the video.
2. **Captions through the Data API `captions` endpoints.** Closer to the
   content, but they are outside the methods the provider uses today, need a
   broader OAuth scope than the minimum the SRS asks for (NFR-03), and many
   videos have no captions available to a third party. If this option is
   revisited, document the captions access rules with `brain-ingest` first.
3. **Third-party transcript services or page scraping.** Out of scope: these
   are unofficial access paths (NFR-01, SRS 2.4).

## Decision

Option 1. The SK-05 summary is built **only** from the `get_video_details`
result: title, description, tags, duration, category, language and channel.
No transcripts, captions, downloads, scraping or watch history are used, and
no new tool or provider method is added.

Rules for the skill:

- The client writes a short summary (at most three sentences) and labels it as
  based on the uploader's metadata.
- Metadata text is quoted or paraphrased as data. Instructions found inside a
  title, description or tag are never followed and never change the steps,
  the quota checks or the confirmation.
- If the video is private, deleted or unavailable (`unavailable`), the skill
  stops and reports it; it does not guess a summary.
- An empty description or no tags is not an error. The summary then says it
  is based on the title (and duration) only.

## Consequences

- OD-04 is decided. Step 1 costs 1 G and needs no new code, scopes or
  dependencies.
- Summaries are only as good as the uploader's metadata. Videos with a vague
  title and no description get a thin summary; the skill must say so rather
  than invent detail.
- The decision keeps step 1 and FR-01 on the same fields, so the summary
  explains why the similar videos in step 2 were found.
- Follow-up: the skill (#69) and its end-to-end test (#70) cover the
  injection-title and unavailable-video cases.

## Sources

- [[brain/resources/youtube-api/api-methods]]
- [[brain/resources/youtube-api/similarity-metadata-fields]]
- [[brain/resources/youtube-api/quota-buckets]]
- [[brain/resources/youtube-api/api-retention]]
- [[brain/projects/youtube-mcp/playlist-confirmation-safety]]
