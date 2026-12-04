---
title: YouTube MCP Second Brain
created: 2026-11-22
source: Step 2 team instructions and the repository documentation
requirements: []
issues: []
---

# YouTube MCP Second Brain

This is the team's entry point for project notes, research, decisions, and work
tracking. The folders follow PARA: inbox, projects, areas, resources, and
archive.

## Project notes

- [[brain/projects/youtube-mcp/overview|Project overview]]
- [[brain/projects/youtube-mcp/stage-3|Stage 3 deliverables and progress]] (current)
- [[brain/projects/youtube-mcp/playlist-confirmation-safety|Playlist confirmation safety]]
- [[brain/projects/youtube-mcp/engagement-analysis-data|Engagement analysis data]]
- [[brain/projects/youtube-mcp/stage-2-ai-session|Stage 2 deliverables AI session]]
- [[brain/projects/youtube-mcp/stage-3-ai-session|Stage 3 and SK-05 AI session]]

## Design and decisions

- [[docs/architecture/System_Design|System design and UML diagrams]]
- [[docs/architecture/Architecture_and_Interface_Plan|Architecture and interface plan]]
- ADR index: `docs/adr/README.md` (ADR-0001 to ADR-0014)
- Traceability: `docs/traceability.md`; plan: `docs/development-plan.md`

## Areas

- [[brain/areas/engineering/review-and-branching|Branching, review and release practice]]

## Skills

`skills/brain-ingest`, `skills/brain-refine`, `skills/brain-query`,
`skills/local-check` and `skills/video-to-playlist`. Their evaluations are in
`docs/testing/README.md`; the CI plan is in `docs/testing/ci-plan.md`.

## Resources and activity

- [[brain/resources/README|How to organise research]]
- [[brain/resources/note-template|Research-note template]]
- [[brain/resources/mcp/mcp-tools-and-elicitation|MCP tools and elicitation]]
- [[brain/resources/mcp/tool-argument-types|Strict and lax argument types for MCP tools]] (D-05)
- [[brain/resources/agent-skills/agent-skills-format|Agent Skills format]]
- [[brain/log|Brain skill-run log]]

## YouTube provider research

- [[brain/resources/youtube-api/api-methods|YouTube API methods and batching]]
- [[brain/resources/youtube-api/quota-buckets|YouTube quota buckets and reset]]
- [[brain/resources/youtube-api/desktop-oauth|Desktop OAuth and PKCE]]
- [[brain/resources/youtube-api/oauth-testing-expiry|OAuth Testing-mode expiry]]
- [[brain/resources/youtube-api/api-retention|API caching and retention]]
- [[brain/projects/youtube-mcp/provider-ai-session|Provider AI session]]

## Similarity and recommendation research

- [[brain/resources/algorithms/metadata-similarity-scoring|Metadata-based similarity scoring (FR-01, FR-02)]]
- [[brain/resources/youtube-api/similarity-metadata-fields|YouTube metadata fields for similarity (FR-01, FR-02)]]
- [[brain/resources/algorithms/content-based-recommendation|Content-based recommendation (FR-03)]]
- [[brain/projects/youtube-mcp/similarity-research-ai-session|Similarity research AI session]]

## Active work

- Stage 3 (testing, CI and SK-05) was accepted by Shashank Peddi
  (`vicky150612`) on 2026-12-04. See
  [[brain/projects/youtube-mcp/stage-3|Stage 3 progress]] and
  [[brain/projects/youtube-mcp/stage-3-review|the Stage 3 review]]; D-07 was
  fixed in PR #102. Testing: [[docs/testing]]; defects: [[docs/defects]].
- Stage 4: complete the recorded live demo and manual readiness checks using
  `scripts/demo_client.py` (ADR-0014).

## Archive

- [[brain/archive/stage-2|Stage 2 deliverables and progress]] and
  [[docs/stage-reviews/stage-2-review|the Stage 2 review]] (tag `v0.2.0`).
- [[brain/archive/stage-1|Stage 1 deliverables and progress]] and
  [[docs/stage-reviews/stage-1-review|the Stage 1 review]]: twelve
  `brain-ingest` research notes, which meets the ten-note minimum.

## Source and relevance

The PARA layout and requested starter notes come from the team's Step 2
instructions. This index is the navigation point for project knowledge and
links the working project notes to the architecture agreement.
