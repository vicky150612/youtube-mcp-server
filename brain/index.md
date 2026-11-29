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
- [[brain/projects/youtube-mcp/stage-1|Stage 1 deliverables and progress]]
- [[brain/projects/youtube-mcp/playlist-confirmation-safety|Playlist confirmation safety]]
- [[brain/projects/youtube-mcp/engagement-analysis-data|Engagement analysis data]]
- [[docs/architecture/Architecture_and_Interface_Plan|Architecture and interface plan]]

## Resources and activity

- [[brain/resources/README|How to organise research]]
- [[brain/resources/note-template|Research-note template]]
- [[brain/resources/mcp/mcp-tools-and-elicitation|MCP tools and elicitation]]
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

- The architecture/interface plan was agreed on 2026-11-29; Stage 2 implements
  it, starting with the library read limits in `providers/live.py`.
- Stage 1 research: twelve `brain-ingest` research notes are recorded (see
  [[brain/log]]), which meets the ten-note minimum.
- Stage 1 status and remaining items: see
  [[brain/projects/youtube-mcp/stage-1|Stage 1 progress]] and
  [[docs/stage-reviews/stage-1-review|the Stage 1 review]].

## Source and relevance

The PARA layout and requested starter notes come from the team's Step 2
instructions. This index is the navigation point for project knowledge and
links the working project notes to the architecture agreement.
