# Architecture Decision Records

Significant design decisions (SE-03). Each ADR cites at least one distilled
Brain note (SB-03) and uses [template.md](template.md). Draft new ADRs with
the `brain-query` skill, accept them through a reviewed PR, and record the
approver and date. Never renumber an ADR; supersede it with a new one.

| ADR | Decision | Status | Requirements |
| --- | --- | --- | --- |
| [0001](0001-provider-boundary.md) | Provider boundary for all YouTube access | Accepted 2026-11-29 | SE-06, NFR-07 |
| [0002](0002-desktop-oauth-grants.md) | Two-stage Desktop OAuth grants | Accepted 2026-11-29 | NFR-03 |
| [0003](0003-quota-and-cache.md) | Quota ledger, pre-checks, metadata cache, library limits | Accepted 2026-11-29 | NFR-02, TQ-06 |
| [0004](0004-elicitation-bound-confirmation.md) | Playlist writes need elicitation bound to the proposal | Accepted 2026-12-02 | FR-05, NFR-04.2 |
| [0005](0005-similarity-scoring.md) | Weighted Jaccard with fixed feature weights | Accepted 2026-12-02 | FR-01, FR-02, OD-07 |
| [0006](0006-python-mcp-sdk-stdio.md) | Python 3.12, official MCP SDK, stdio | Accepted 2026-12-02 | NFR-09, OD-01 |
| [0007](0007-engagement-definition.md) | Engagement = distinct library items per source | Accepted 2026-12-02 | FR-04, OD-05 |
| [0008](0008-playlist-tolerance-and-language.md) | ±10% duration tolerance; unknown language opt-in | Accepted 2026-12-02 | FR-05, OD-06 |
| [0009](0009-mcp-tools-only-surface.md) | Tools only, no MCP resources | Accepted 2026-12-02 | NFR-09 |
| [0010](0010-local-check-fixture-mode.md) | local-check runs in fixture mode | Accepted 2026-12-02 | SK-04, OD-08 |
| [0011](0011-candidate-retrieval-under-search-budget.md) | Two search pages per tool call | Accepted 2026-12-02 | NFR-02, OD-09 |
| [0012](0012-seeded-playlist-proposals.md) | `propose_playlist` accepts up to 50 seed video IDs (no search) | Accepted 2026-12-04 | SK-05, FR-05 |
| [0013](0013-video-summary-source.md) | SK-05 summary from `get_video_details` metadata only (decides OD-04) | Accepted 2026-12-04 | SK-05, NFR-01, OD-04 |
| [0014](0014-demo-client.md) | Stage 4 demo on the SDK-based `scripts/demo_client.py`; an AI client only if it passes the elicitation check (decides OD-02) | Accepted 2026-12-04 | NFR-09, FR-05, OD-02 |

OD-02 and OD-04, the decisions left open after Stage 2, are now covered by ADR-0014 and ADR-0013.
ADRs 0012-0014 were approved by Shashank Peddi (`vicky150612`) on 2026-12-04.
