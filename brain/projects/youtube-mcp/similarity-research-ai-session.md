---
title: Similarity and recommendation research AI session
created: 2026-11-29
source: Claude Code running the brain-ingest skill; Claude chat for planning and review; SRS v1.0; saved copies of official Google pages
requirements: [FR-01, FR-02, FR-03, SK-01, AIP-03]
issues: [9, 10, 11]
type: ai-session
author: ChadDadChag
---

# Similarity and recommendation research AI session

Goal. Add Stage 1 research notes for FR-01 to FR-03 using the brain-ingest
skill, covering metadata similarity scoring, the API fields behind it, and
content-based recommendation.

What worked. Claude Code ran brain-ingest three times and produced
[[brain/resources/algorithms/metadata-similarity-scoring]],
[[brain/resources/youtube-api/similarity-metadata-fields]] and
[[brain/resources/algorithms/content-based-recommendation]]. Giving it
official pages as locally saved PDFs worked reliably. Reading the provider
code read-only alongside the SRS surfaced concrete gaps for FR-01 to FR-03.

What failed and was corrected.
- Claude Code's web fetch was blocked for Wikipedia and
  developers.google.com (148-byte responses). I supplied the Wikipedia
  section text myself and saved the Google pages as PDFs instead.
- A Wikipedia revision ID was added to a citation without support from the
  supplied text; it was removed.
- The fields note misstated the SRS rule for unparseable durations; it was
  corrected to "unusable for duration constraints" (§6.3).
- Google pages were first cited at /youtube/v3/docs/ URLs; the saved copies
  show /youtube/data/reference/rest/v3/ URLs, so the citations were updated.
- One open question on tie-breaking was already answered by the
  architecture plan; it was reworded.
- Claude Code checked issue #11 on GitHub despite a no-web instruction
  (read-only, no changes).
All edits were reviewed by me before committing; no AI tool committed or
pushed.

Pending. Team review of the three notes. Raise these code gaps with the
provider owner: no video URL parsing yet (FR-01.1), empty descriptions
stored as "" instead of None, Channel.recent_uploads never filled, the
library quota pre-check not covering the full read, and "Unavailable video"
placeholders that the FR-03 profile must skip.

[[brain/projects/youtube-mcp/stage-1]]