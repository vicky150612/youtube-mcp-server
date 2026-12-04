---
title: Brain skill-run log
created: 2026-11-22
source: Team-maintained record; initialized from Step 2 instructions
requirements: []
issues: []
---

# Brain skill-run log

Record each Brain skill run here with its date, purpose, output notes, and
relevant requirement, issue, or pull request references.

## Runs

- **2026-11-22 — `brain-ingest` (SK-01):** Reviewed the SRS v1.0, architecture
  plan, official MCP tool/elicitation documentation, and official Agent Skills
  specification. Added four concise notes:
  - [[brain/resources/mcp/mcp-tools-and-elicitation]]
  - [[brain/resources/agent-skills/agent-skills-format]]
  - [[brain/projects/youtube-mcp/playlist-confirmation-safety]]
  - [[brain/projects/youtube-mcp/engagement-analysis-data]]
  Related issues: #8, #12, #13, #14, #15. Related PRs: #20, #21, #24.

- **2026-11-28 - brain-ingest (SK-01):** Summarised official Google sources on
  the API endpoints, quota, Desktop consent, Testing-mode expiry, and
  caching. Added five notes listed in [[brain/index#YouTube provider research]].
  Related issues: #3 and #16 through #19. Merged in PR #26.

- **2026-11-29 - brain-ingest (SK-01):** Summarised the SRS v1.0 similarity
  rules (CON-03, §4 ranking rules, FR-01.4/01.6, FR-02.3, NFR-10, §6.3), the
  Project Statement Implementation Note, and Wikipedia, Jaccard index,
  'Weighted Jaccard similarity and distance' (accessed 2026-11-29). The
  automated fetch failed, so the Wikipedia claims were rechecked against
  section text the user supplied. Added
  [[brain/resources/algorithms/metadata-similarity-scoring]].
  Requirements: FR-01, FR-02, CON-03, NFR-10. Related issues: #9, #10.
  Merged in PR #27.

- **2026-11-29 - brain-ingest (SK-01):** Mapped FR-01/FR-02 similarity
  features to YouTube API fields and their missing or hidden cases. Sources:
  saved copies (accessed 2026-11-29) of the official Videos, Channels,
  channels.list and search.list reference pages; the SRS v1.0 (FR-01.1-01.3,
  FR-01.6, FR-02.1-02.2, FR-02.4, §3.3, NFR-06.2, §6.3); and a read-only
  review of the provider code. Added
  [[brain/resources/youtube-api/similarity-metadata-fields]].
  Requirements: FR-01, FR-02, NFR-06.2. Related issues: #9, #10.
  Merged in PR #27.

- **2026-11-29 - brain-ingest (SK-01):** Summarised content-based filtering
  for FR-03. Sources: saved copies (accessed 2026-11-29) of the Google ML
  course content-based basics and summary pages; the SRS v1.0 (§2.7, §3.3,
  §4 intro, FR-03.1-03.5, NFR-10, BR-02, §6.3 Retention); the architecture
  plan; and a read-only review of the provider code. Added
  [[brain/resources/algorithms/content-based-recommendation]].
  Requirements: FR-03, BR-02, NFR-10. Related issue: #11. Merged in PR #27.

- **2026-12-02 - brain-refine (SK-02):** Evaluation on the seeded vault
  `tests/fixtures/brain_refine_eval/seeded/`: merged the duplicate quota note,
  repaired one broken link, filed one unfiled note, and added missing metadata.
  `brain_audit.py` went from 2 errors and 7 warnings to 0 and 0. Results are in
  `docs/testing/README.md`.

- **2026-12-02 - brain-refine (SK-02):** Real vault run. Before: 0 errors and
  0 warnings, but the content was stale. Moved `projects/youtube-mcp/stage-1.md`
  to [[brain/archive/stage-1]] with a pointer to its successor and relinked its
  three inbound links. Added [[brain/archive/stage-2]],
  [[brain/projects/youtube-mcp/stage-2-ai-session]] and
  [[brain/areas/engineering/review-and-branching]] (first `areas/` note).
  Corrected the stale "Review PR pending" entries above to the verified PRs
  #26 and #27, and updated [[brain/resources/README]] and
  [[brain/projects/youtube-mcp/overview]]. Restructured [[brain/index]] with
  design, areas, skills and archive sections. After: 0 errors, 0 warnings.
  Requirements: SK-02, SB-01, SB-02.

- **2026-12-02 - brain-query (SK-03):** Q1 "How long do OAuth refresh tokens
  last in Testing mode and what must the server do?" was fully answered from
  [[brain/resources/youtube-api/oauth-testing-expiry]]. Q2 "Which MCP client
  will be used for the Stage 4 demo?" is not in the vault (OD-02 is open);
  reported as such.

- **2026-12-02 - brain-query (SK-03):** Drafted `docs/adr/0005-similarity-scoring.md`
  from [[brain/resources/algorithms/metadata-similarity-scoring]],
  [[brain/resources/youtube-api/similarity-metadata-fields]] and
  [[brain/projects/youtube-mcp/similarity-research-ai-session]]. ADRs
  0004 and 0006-0011 were drafted the same way, each citing at least one
  distilled note. They were proposals at the time and were accepted in PR #61.
  Requirements: SE-03, SB-03.

- **2026-12-03 - brain-ingest (SK-01), Stage 3 evaluation:** Summarised the
  official Pydantic Strict Mode and Conversion Table pages (accessed
  2026-12-03) and the server probe behind defect D-05. Added
  [[brain/resources/mcp/tool-argument-types]] and an index entry.
  Requirements: NFR-04, TQ-04. Related issue: #77.

- **2026-12-03 - brain-refine (SK-02), Stage 3 evaluation:** Re-ran the audit
  on `tests/fixtures/brain_refine_eval/`: seeded vault 2 errors, 7 warnings;
  refined vault 0 and 0. Real vault: 0 errors, 0 warnings.

- **2026-12-03 - brain-query (SK-03), Stage 3 evaluation:** Q1 "How many
  `search.list` calls are available per day, and what does one search page
  cost?" was answered from [[brain/resources/youtube-api/quota-buckets]] (a
  separate 100-call daily bucket; every page is one request). Search ranked
  that note 8th because it never says `search.list`; the index walk found it.
  Q2 "Which desktop AI clients support MCP form elicitation?" is not in the
  vault: [[brain/resources/mcp/mcp-tools-and-elicitation]] lists it as an open
  question (see ADR-0014).

- **2026-12-03 - brain-refine (SK-02):** Stage 3 real vault run. Moved
  `projects/youtube-mcp/stage-2.md` to [[brain/archive/stage-2]] with a
  pointer to its successor and relinked its inbound links. Added
  [[brain/projects/youtube-mcp/stage-3]] and
  [[brain/projects/youtube-mcp/stage-3-ai-session]]. Added the method names
  to [[brain/resources/youtube-api/quota-buckets]] for the SK-03 ranking
  finding (its score rose, but it still ranks 8th: a `brain_search.py`
  follow-up), and updated [[brain/index]] and
  [[brain/projects/youtube-mcp/overview]]. Requirements: SB-01, SB-02,
  AIP-03. Issue #72.

## Source and relevance

This log is the project record for Brain skill runs, as requested in Step 2.
Use [[brain/index|the Second Brain index]] to navigate the resulting notes.
