# Traceability Matrix

Requirement → issue → PR → test → skill → Brain note (SE-05). Requirement IDs
are from the SRS. Update this file in the same PR that changes a requirement's
code, tests, skill or notes. Last updated 2026-12-04 (Stage 3: issues #63 to #79
merged in PRs #81 to #97; D-07 fixed in PR #102).

Issues and PRs are in
[vicky150612/youtube-mcp-server](https://github.com/vicky150612/youtube-mcp-server).
Stage 2 deliverables were merged in PR #49. Per repository-owner direction,
individual Stage 2 issues were deleted; `-` means no issue was retained.

## Functional requirements

| Req | Issues | PRs | Tests | Skill | Brain notes / ADRs |
| --- | --- | --- | --- | --- | --- |
| FR-01 Similar videos | #7, #9, #64 | #34, #42, #48, #83, #87 | `tests/unit/test_similarity_scoring.py`, `test_validation.py`, `tests/integration/test_similar_videos.py`, `tests/e2e/test_workflows.py::test_fr01_find_similar_videos`, `tests/e2e/test_video_to_playlist.py` (step 2) | video-to-playlist | [[brain/resources/algorithms/metadata-similarity-scoring]], [[brain/resources/youtube-api/similarity-metadata-fields]]; ADR-0005, ADR-0011 |
| FR-02 Similar channels | #10 | #43, #48 | `tests/unit/test_channel_scoring.py`, `tests/integration/test_similar_channels.py`, `test_workflows.py::test_fr02_find_similar_channels` | - | [[brain/resources/algorithms/metadata-similarity-scoring]]; ADR-0005 |
| FR-03 Recommendations | #11 | #44, #48 | `tests/unit/test_recommendation.py`, `tests/integration/test_recommendations.py`, `test_workflows.py::test_fr03_recommend_videos_with_filters` | - | [[brain/resources/algorithms/content-based-recommendation]]; ADR-0003, ADR-0005 |
| FR-04 Engagement analysis | #12 | #45, #48, #49 (library limits) | `tests/unit/test_analysis.py`, `tests/integration/test_engagement_analysis.py`, `tests/integration/test_live_library.py`, `test_workflows.py::test_fr04_analyse_engagement_with_two_periods` | - | [[brain/projects/youtube-mcp/engagement-analysis-data]]; ADR-0007, ADR-0003 |
| FR-05 Playlist creation | #13, #14, #15, #64, #65, #66, #99 | #46, #47, #48, #83, #84, #85, #87 | `tests/unit/test_playlist_selection.py`, `test_playlist_analysis.py`, `tests/integration/test_playlist_proposals.py` (incl. seeded proposals), `test_playlist_creation.py`, `test_workflows.py::test_fr05_*` (accept, decline, no elicitation, replay, cancel), `tests/e2e/test_video_to_playlist.py`; `tests/unit/test_security_gaps.py::test_question_quota_matches_documented_creation_cost` (D-06) | video-to-playlist | [[brain/projects/youtube-mcp/playlist-confirmation-safety]], [[brain/resources/mcp/mcp-tools-and-elicitation]]; ADR-0004, ADR-0008, ADR-0012 |

## Non-functional requirements

| Req | Issues | PRs | Tests | Skill | Brain notes / ADRs |
| --- | --- | --- | --- | --- | --- |
| NFR-01 Official API only | #16 | #26, #38 | `tests/unit/test_live_mapping.py` (only `googleapis.com/youtube/v3`); dependency review | - | [[brain/resources/youtube-api/api-methods]]; ADR-0001 |
| NFR-02 Quota and caching | #18, #19, #64, #99 | #26, #40, #41, #49, #83 | `tests/unit/test_quota_manager.py`, `test_cache.py`, `tests/integration/test_live_library.py::test_library_pre_check_rejects_before_any_request` | local-check (no quota) | [[brain/resources/youtube-api/quota-buckets]], [[brain/resources/youtube-api/api-retention]]; ADR-0003, ADR-0011 |
| NFR-03 OAuth, re-authorisation | #17, #78 | #26, #39, #94 | `tests/unit/test_oauth.py`, `test_oauth_flow.py`, `test_workflows.py::test_unauthorised_user_gets_auth_required` | - | [[brain/resources/youtube-api/desktop-oauth]], [[brain/resources/youtube-api/oauth-testing-expiry]]; ADR-0002 |
| NFR-04 Validation, prompt injection | #7, #14, #77, #98 | #34, #47, #90 | `tests/unit/test_validation.py`, `test_workflows.py::test_invalid_input_returns_error_envelope_without_provider_calls`, injection titles in `tests/fixtures/provider.json` used by `test_playlist_creation.py`, `tests/e2e/test_strict_arguments.py` (D-05), `tests/unit/test_security_gaps.py` | video-to-playlist (Stage 3) | [[brain/projects/youtube-mcp/playlist-confirmation-safety]]; ADR-0004 |
| NFR-05 Secrets, personal data | #77 | #26, #90 | CI gitleaks scan; synthetic fixtures only; `tests/unit/test_security_gaps.py` (secrets, personal data) | - | [[brain/areas/engineering/review-and-branching]] |
| NFR-06 Typed errors | #4, #8 | #32, #35 | `tests/unit/test_errors.py`, `test_schemas.py`, `test_live_mapping.py`, `tests/e2e/test_server.py` | - | Interface Plan Section 5 |
| NFR-07 Provider isolation | #3, #5 | #31, #37 | `tests/unit/test_provider_protocol.py`, `test_fixture_provider.py` | - | [[brain/resources/youtube-api/api-methods]]; ADR-0001 |
| NFR-08 Deterministic CI, live separation | #6, #75, #76 | #26, #33, #88, #89, #92 | `.github/workflows/ci.yml` (offline, coverage gate), `.github/workflows/live.yml` (weekly, capped), `constraints.txt` (pins); [docs/testing/ci-plan.md](testing/ci-plan.md) | local-check | ADR-0010 |
| NFR-09 MCP compatibility | #8, #15, #73 | #35, #48, #91 | `tests/e2e/test_workflows.py::test_lists_all_ten_tools_with_read_only_hints`, `tests/e2e/test_server.py`, `tests/e2e/test_demo_client.py` | local-check | [[brain/resources/mcp/mcp-tools-and-elicitation]]; ADR-0006, ADR-0009 |
| NFR-10 Deterministic computation | #9, #12, #100 | #42, #45, #102 | `tests/unit/test_similarity_scoring.py`, `test_analysis.py`, `tests/unit/test_brain_search.py::test_ranking_is_deterministic`, `::test_short_exact_note_beats_long_partial_matches` | - | [[brain/resources/algorithms/metadata-similarity-scoring]]; ADR-0005 |
| NFR-11 Documentation | - | #49 | `scripts/validate_docs.py` in CI | - | [docs/api/tools.md](api/tools.md), [docs/api/provider.md](api/provider.md), [System_Design.md](architecture/System_Design.md) |

## Skill requirements

| Req | Issues | PRs | Tests / evaluation | Skill file | Brain notes |
| --- | --- | --- | --- | --- | --- |
| SK-01 brain-ingest | #71 | #24, #25, #27, #30, #93 | Stage 1 evaluation in [docs/testing/README.md](testing/README.md); Stage 3 evaluation 2026-12-03 | `skills/brain-ingest/SKILL.md` | [[brain/resources/agent-skills/agent-skills-format]], [[brain/log]] |
| SK-02 brain-refine | #71 | #49, #93 | `tests/unit/test_brain_audit.py`; seeded vault `tests/fixtures/brain_refine_eval/`; evaluation 2026-12-02; Stage 3 evaluation 2026-12-03 | `skills/brain-refine/SKILL.md` | [[brain/resources/agent-skills/agent-skills-format]], [[brain/resources/README]] |
| SK-03 brain-query | #71, #100 | #49, #93, #102 | `tests/unit/test_brain_search.py`; evaluation 2026-12-02 (ADR-0005 draft); Stage 3 evaluation 2026-12-03 (finding D-07, fixed by #102) | `skills/brain-query/SKILL.md` | [[brain/resources/agent-skills/agent-skills-format]], [[brain/index]] |
| SK-04 local-check | #71, #78 | #26, #49, #93, #94 | `tests/unit/test_local_check.py`, `tests/integration/test_local_check_server.py`; evaluation 2026-12-02; Stage 3 evaluation 2026-12-03 | `skills/local-check/SKILL.md` | [[brain/resources/youtube-api/quota-buckets]], [[brain/areas/engineering/review-and-branching]]; ADR-0010 |
| SK-05 video-to-playlist | #63, #64, #65, #66, #68, #69, #70, #71 | #81, #82, #83, #84, #85, #86, #87, #93 | `tests/e2e/test_video_to_playlist.py` (accept, decline, no elicitation, injection, over budget); seeded-path tests in `tests/integration/test_playlist_proposals.py`; evaluation 2026-12-03 in [docs/testing/README.md](testing/README.md) | `skills/video-to-playlist/SKILL.md` | [[brain/projects/youtube-mcp/playlist-confirmation-safety]], [[brain/resources/mcp/mcp-tools-and-elicitation]], [[brain/resources/youtube-api/quota-buckets]]; ADR-0012, ADR-0013 |

## Decision records

| Decision | Status | Record |
| --- | --- | --- |
| OD-02 Demo MCP client | Decided 2026-12-03 (#73): `scripts/demo_client.py` on the official SDK; an AI client for SK-05 only if it passes the elicitation check; `tests/e2e/test_demo_client.py` | [ADR-0014](adr/0014-demo-client.md) |
| OD-04 Video summary source for SK-05 | Decided 2026-12-03 (#68): metadata from `get_video_details` only, no transcripts or scraping | [ADR-0013](adr/0013-video-summary-source.md) |

## Testing requirements

| Req | Evidence |
| --- | --- |
| TQ-01 Unit tests | `tests/unit/` (similarity scoring, duration parsing, playlist constraints, validation, quota, models) |
| TQ-02 Integration tests | `tests/integration/` (each service with `FixtureProvider`; `LiveProvider` with `httpx.MockTransport`) |
| TQ-03 System tests per FR | `tests/e2e/test_workflows.py` (one or more per FR-01 to FR-05 through an MCP client); numbered test cases TC-01 to TC-43 in [docs/testing.md](testing.md) |
| TQ-04 Negative tests | invalid IDs: `test_validation.py`; private/deleted: `test_similar_videos.py`, seeded proposals in `test_playlist_proposals.py` (#66); missing tags: `test_similarity_scoring.py`; quotaExceeded, youtubeSignupRequired, rate limiting: `test_live_mapping.py`, rate limit during creation in `test_playlist_creation.py`; expired tokens: `test_oauth_flow.py`; strict argument types (D-05): `tests/e2e/test_strict_arguments.py`; scopes, secrets, personal data and confirmation-text injection: `tests/unit/test_security_gaps.py`. Gap review 2026-12-03 (#77) in [testing/README.md](testing/README.md#negative-and-security-test-review-tq-04-77) |
| TQ-05 CI on fixtures, separate live workflow | `ci.yml`, `live.yml`; plan and results in [docs/testing/ci-plan.md](testing/ci-plan.md) (#74) |
| TQ-06 Over-budget rejected before calls | `test_quota_manager.py`, `test_live_library.py`, service integration tests asserting `FixtureProvider.calls == []`, seeded proposals (`test_seeded_over_budget_makes_zero_provider_calls`), SK-05 e2e over-budget tests |
| TQ-07 Skill evaluations per stage | [docs/testing.md](testing.md) section 4 and [docs/testing/README.md](testing/README.md) (Stage 3 rows 2026-12-03, #71) |
| TQ-08 Regression tests for defects | Defect log in [docs/defects.md](defects.md), issues labelled `defect` (D-05: `tests/e2e/test_strict_arguments.py`) |

## Process requirements

| Req | Evidence |
| --- | --- |
| SE-01 SRS | `YT-MCP-SRS.pdf` v1.0 (kept out of Git by team decision) |
| SE-02 Design and UML | [System_Design.md](architecture/System_Design.md), [Interface Plan](architecture/Architecture_and_Interface_Plan.md) |
| SE-03 ADRs | [docs/adr/](adr/README.md) |
| SE-04 Development plan | [development-plan.md](development-plan.md) |
| SE-05 Traceability | this file |
| SE-06 Provider interface | ADR-0001 |
| SE-07 User and API docs | [README](../README.md), [docs/api/tools.md](api/tools.md), [docs/api/provider.md](api/provider.md) |
| SB-01 to SB-06 | [[brain/index]], [[brain/log]], [[brain/areas/engineering/review-and-branching]], stage reviews in `docs/stage-reviews/`; Stage 3 review in [[brain/projects/youtube-mcp/stage-3-review]] |
| AIP-03 AI sessions | [[brain/projects/youtube-mcp/provider-ai-session]], [[brain/projects/youtube-mcp/similarity-research-ai-session]], [[brain/projects/youtube-mcp/stage-2-ai-session]], [[brain/projects/youtube-mcp/stage-3-ai-session]] |
