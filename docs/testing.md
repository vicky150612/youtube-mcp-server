# Testing: Plan, Test Cases and Results

The Stage 3 testing deliverable: the testing plan, the test cases, execution
results and skill evaluation results (TQ-01 to TQ-08). Supporting detail:

- [testing/README.md](testing/README.md): how to run, coverage, dependency
  pins, live smoke, the TQ-04 and security gap review, Stage 4 readiness and
  the full dated skill evaluation record.
- [testing/ci-plan.md](testing/ci-plan.md): CI gates, determinism rules, the
  live quota budget and results of real CI runs.
- [defects.md](defects.md): the defect log with regression tests.

## 1. Testing plan

| Level | Requirement | Where | Runs |
| --- | --- | --- | --- |
| Unit | TQ-01 | `tests/unit/` | every PR (`ci.yml`) and `local-check` |
| Integration | TQ-02 | `tests/integration/`: services with `FixtureProvider`, `LiveProvider` with `httpx.MockTransport` | every PR |
| System (end-to-end) | TQ-03 | `tests/e2e/`: a real MCP client over stdio against the fixture server | every PR |
| Negative and security | TQ-04, Project 1 security list | across all three levels; gap review in [testing/README.md](testing/README.md#negative-and-security-test-review-tq-04-77) | every PR |
| Fixtures only in CI; separate live check | TQ-05 | `ci.yml` is offline; `live.yml` is weekly, read-only, capped at 200 general units and 2 searches | PR / weekly |
| Quota rejection before calls | TQ-06 | over-budget tests assert zero provider calls | every PR |
| Skill evaluations | TQ-07 | dated rows in [testing/README.md](testing/README.md#skill-evaluations-tq-07) | before each stage submission |
| Regression tests per defect | TQ-08 | [defects.md](defects.md) | every PR |

**Entry criteria:** the change is on a task branch with an issue. **Exit
criteria:** all gates in `ci.yml` pass (build, ruff, whitespace, pytest with
coverage of at least 85% line + branch, MCP smoke, docs and skill validation,
gitleaks), and a defect found during testing has an issue and a regression
test. All test data is synthetic (`tests/fixtures/`); no real user data.

## 2. Test cases

"Test" names the automated test that implements the case; all are in
`tests/`. Every case passed in the run in section 3.

### System tests per functional requirement (TQ-03)

| ID | Req | Case | Expected | Test |
| --- | --- | --- | --- | --- |
| TC-01 | FR-01 | Similar videos for a valid video reference | ranked list with scores and reasons | `e2e/test_workflows.py::test_fr01_find_similar_videos` |
| TC-02 | FR-01 | Source video without tags or description | still scored and returns results | `integration/test_similar_videos.py::test_source_without_tags_or_description_still_returns_results` |
| TC-03 | FR-01 | Private or missing source video | `not_found` / unavailable, no ranking | `integration/test_similar_videos.py::test_private_or_missing_source_is_unavailable` |
| TC-04 | FR-02 | Similar channels for a channel reference | ranked channels | `e2e/test_workflows.py::test_fr02_find_similar_channels` |
| TC-05 | FR-03 | Recommendations with filters for a signed-in user | ranked videos matching the filters | `e2e/test_workflows.py::test_fr03_recommend_videos_with_filters` |
| TC-06 | FR-03 | User not signed in | `auth_required` with `--authorise` next action | `e2e/test_workflows.py::test_unauthorised_user_gets_auth_required` |
| TC-07 | FR-04 | Engagement analysis with two periods | top channels and categories, trends, durations, period comparison | `e2e/test_workflows.py::test_fr04_analyse_engagement_with_two_periods` |
| TC-08 | FR-05 | Propose, then create after the user accepts the elicitation | private playlist created | `e2e/test_workflows.py::test_fr05_propose_then_create_after_elicitation_accept` |
| TC-09 | FR-05 | User declines or does not confirm | `confirmation_failed`, no writes | `e2e/test_workflows.py::test_fr05_declined_or_unconfirmed_elicitation_creates_nothing` |
| TC-10 | FR-05 | Client without elicitation | fails closed, no writes, manual export | `e2e/test_workflows.py::test_fr05_client_without_elicitation_fails_closed` |
| TC-11 | FR-05 | Replay a used proposal | `proposal_invalid`, no duplicate playlist | `e2e/test_workflows.py::test_fr05_replay_creates_no_duplicate` |
| TC-12 | FR-05 | Cancel, then try to create | `proposal_invalid` | `e2e/test_workflows.py::test_fr05_cancel_then_create_is_rejected` |
| TC-13 | FR-05 | Proposal expires after 15 minutes | `proposal_invalid` | `integration/test_playlist_creation.py::test_expired_window_is_exactly_fifteen_minutes` |
| TC-14 | NFR-09 | Server lists all ten tools with read-only hints | ten tools, correct hints | `e2e/test_workflows.py::test_lists_all_ten_tools_with_read_only_hints` |

### Product skill `video-to-playlist` (SK-05)

| ID | Case | Expected | Test |
| --- | --- | --- | --- |
| TC-15 | All five steps: summarise, similar videos, seeded proposal, confirm, create, analysis | private playlist and a one-line analysis | `e2e/test_video_to_playlist.py::test_accept_path_runs_all_five_steps_and_creates_the_playlist` |
| TC-16 | Decline in three ways | no writes | `e2e/test_video_to_playlist.py::test_decline_paths_make_no_writes` |
| TC-17 | Client without elicitation | no writes | `e2e/test_video_to_playlist.py::test_client_without_elicitation_makes_no_writes` |
| TC-18 | Prompt-injection title in a seed | the question still appears; no write without `yes` | `e2e/test_video_to_playlist.py::test_injection_title_cannot_bypass_confirmation` |
| TC-19 | Injection title, user accepts | playlist stays private | `e2e/test_video_to_playlist.py::test_injection_title_accepted_still_creates_a_private_playlist` |
| TC-20 | Search budget exhausted | rejected before any provider call | `e2e/test_video_to_playlist.py::test_over_budget_search_is_rejected_before_provider_calls` |
| TC-21 | Write budget exhausted | rejected before any write | `e2e/test_video_to_playlist.py::test_over_budget_write_is_rejected_before_any_write` |
| TC-22 | Private, deleted and unusable seeds | skipped and listed in `skipped_seeds` | `integration/test_playlist_proposals.py::test_private_deleted_and_unusable_seeds_are_skipped` |
| TC-23 | Seeded proposal with unknown cost | fails closed before provider calls | `integration/test_playlist_proposals.py::test_seeded_unknown_cost_fails_closed_before_provider_calls` |

### Negative tests (TQ-04) and quota (TQ-06)

| ID | TQ-04 case | Expected | Test |
| --- | --- | --- | --- |
| TC-24 | Invalid or malformed video IDs | `invalid_input`, never reaches the provider | `unit/test_validation.py::test_video_id_rejects_malformed_and_injection`, `integration/test_provider_tools.py::test_invalid_video_refs_never_reach_provider` |
| TC-25 | Malformed tool input over MCP | error envelope, zero provider calls | `e2e/test_workflows.py::test_invalid_input_returns_error_envelope_without_provider_calls` |
| TC-26 | Wrong JSON types (`"5"`, `true`, `"yes"`) | rejected, no coercion (D-05) | `e2e/test_strict_arguments.py::test_wrong_json_types_are_rejected_without_provider_calls` |
| TC-27 | Private or deleted videos | omitted or `not_found` | `unit/test_live_mapping.py::test_private_and_missing_videos_are_omitted_from_public_reads`, `integration/test_provider_tools.py::test_private_or_deleted_video_is_unavailable` |
| TC-28 | Missing tags | still scored | `unit/test_similarity_scoring.py::test_source_without_tags_or_description_is_still_scored` |
| TC-29 | `quotaExceeded` from the API | bucket marked exhausted until reset | `unit/test_live_mapping.py::test_quota_exceeded_exhausts_bucket_and_reports_reset` |
| TC-30 | `youtubeSignupRequired` (account without a channel) | `youtube_signup_required`, no partial state | `integration/test_playlist_creation.py::test_no_channel_leaves_no_partial_state`, `::test_no_channel_at_creation_restores_state` |
| TC-31 | Expired access token | refreshed from the secure store | `unit/test_oauth_flow.py::test_expired_access_token_refreshes_from_store` |
| TC-32 | Revoked or expired refresh token (`invalid_grant`) | token erased, re-authorisation required | `unit/test_oauth.py::test_invalid_grant_erases_token_until_explicit_reauthorisation`, `integration/test_recommendations.py::test_expired_token_during_library_read_is_auth_required` |
| TC-33 | Rate limiting | one retry, then `rate_limited` | `unit/test_live_mapping.py::test_rate_limit_retries_once_then_raises`, `::test_rate_limit_retry_then_success` |
| TC-34 | Rate limit during playlist creation | stops adding, rest reported as failed | `integration/test_playlist_creation.py::test_rate_limit_mid_creation_stops_adding_and_reports_rest_as_failed` |
| TC-35 | Malformed API responses | `provider_error` | `unit/test_live_mapping.py::test_malformed_responses_become_provider_error` |
| TC-36 | Over budget, for every service (TQ-06) | rejected, zero provider calls | `integration/test_similar_videos.py`, `test_similar_channels.py`, `test_recommendations.py`, `test_engagement_analysis.py`, `test_playlist_proposals.py`: `test_over_budget_makes_zero_provider_calls`; `unit/test_quota_manager.py::test_over_budget_raises_and_records_nothing` |

### Security tests (Project 1 security list)

| ID | Area | Expected | Test |
| --- | --- | --- | --- |
| TC-37 | OAuth minimum scopes | only the two YouTube scopes exist; read grant never asks for write; unexpected scope rejected | `unit/test_security_gaps.py::test_only_the_two_minimum_youtube_scopes_exist`, `unit/test_oauth_flow.py::test_read_grant_never_requests_write_scope_until_playlist_creation`, `::test_unexpected_scope_is_rejected` |
| TC-38 | Missing write scope | no writes | `integration/test_playlist_creation.py::test_missing_write_scope_makes_no_writes` |
| TC-39 | Secrets | no keys, tokens or client secrets in the repository | `unit/test_security_gaps.py::test_no_secrets_in_repository_text`; gitleaks in CI |
| TC-40 | Prompt injection in titles | never triggers writes | `integration/test_playlist_creation.py::test_injection_style_titles_trigger_no_write`, `unit/test_fixture_provider.py::test_injection_title_never_triggers_writes` |
| TC-41 | Injection that adds lines to the question | titles cannot add lines; long titles truncated | `unit/test_security_gaps.py::test_titles_cannot_add_lines_to_the_confirmation_question`, `::test_long_titles_are_truncated_in_the_question` |
| TC-42 | Confirmation shows the true cost | question total matches `tools.md` (D-06) | `unit/test_security_gaps.py::test_question_quota_matches_documented_creation_cost` |
| TC-43 | Personal data | owner is a one-way fingerprint; fixtures hold no email addresses | `unit/test_security_gaps.py::test_account_fingerprint_is_a_hash_not_the_channel_id`, `::test_fixtures_contain_no_email_addresses_or_real_accounts` |

## 3. Execution results

| Date | Where | Commit | Result |
| --- | --- | --- | --- |
| 2026-12-03 | GitHub Actions `ci.yml`, PRs #81 to #97 and each merge | `fa9a758` (last merge) | PASS on all 17 PRs and merges; coverage 91.05% line + branch (threshold 85%) |
| 2026-12-03 | GitHub Actions `live.yml` (manual) | `e4a3da5` | PASS: live search and public metadata retrieval |
| 2026-12-04 | local, Windows, Python 3.12.4 | `90e60cb` | PASS: 645 passed, 1 skipped (646 collected: 448 unit, 138 integration, 60 e2e); ruff, docs validation and Brain audit clean; `local-check` 5/5 |
| 2026-12-04 | GitHub Actions `ci.yml`, PR #102 and merge to `main` | `241208b` / `90e60cb` | PASS on both runs |

The one local skip is `unit/test_oauth_flow.py` (the protected-file token
fallback is POSIX only); it runs in CI on Linux. Full CI history: [testing/ci-plan.md](testing/ci-plan.md#results).

## 4. Skill evaluation results (TQ-07)

Stage 3 evaluations, 2026-12-03. Full rows and earlier stages:
[testing/README.md](testing/README.md#skill-evaluations-tq-07).

| Skill | Evaluation | Result |
| --- | --- | --- |
| SK-01 `brain-ingest` | Ingest the Pydantic strict-mode sources behind D-05 | PASS |
| SK-02 `brain-refine` | Seeded vault (2 errors, 7 warnings to 0 and 0) and the real vault | PASS |
| SK-03 `brain-query` | Answerable quota question; unanswerable client question | PASS, with finding D-07 |
| SK-04 `local-check` | Clean run 5/5; deliberately broken run reports FAIL | PASS |
| SK-05 `video-to-playlist` | Accept over the stdio fixture server; decline; no elicitation; 9 automated cases | PASS, with finding D-06 (fixed) |
