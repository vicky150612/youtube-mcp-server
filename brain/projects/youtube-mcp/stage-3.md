---
title: Stage 3 deliverables and progress
created: 2026-12-03
source:
  - "SDLC_and_Workflow.pdf section 7 (Stage 3 - testing and CI), as summarised in docs/development-plan.md"
  - "GitHub issues #63 to #79 (read 2026-12-03)"
  - "PRs #81 to #97 and #102 merged to main, 2026-12-04; defect issues #98 to #100"
requirements: [SK-05, FR-05, FR-01, TQ-01, TQ-02, TQ-03, TQ-04, TQ-05, TQ-06, TQ-07, TQ-08, NFR-08, SE-03, SE-05, SB-01, SB-02]
issues: [63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 98, 99, 100]
---

# Stage 3 deliverables and progress

## Stage 3 acceptance criteria

The Stage 3 goal in [[docs/development-plan]]: a continuous testing and CI
plan with results, the `video-to-playlist` skill (SK-05) with test results, a
defect log with regression tests, and the Stage 3 review note. Stage 3 was
approved by Shashank Peddi (`vicky150612`) on 2026-12-04. Create tag `v0.3.0`
from `main` after the approved submission is merged.

## Deliverables (status 2026-12-04; merged in PRs #81 to #97)

| Issue | Deliverable | Status | Evidence |
| --- | --- | --- | --- |
| #63 | ADR-0012 seeded proposals | Accepted 2026-12-04 | `docs/adr/0012-seeded-playlist-proposals.md` |
| #68 | ADR-0013 summary source (OD-04) | Accepted 2026-12-04 | `docs/adr/0013-video-summary-source.md` |
| #64 | `seed_video_ids` on `propose_playlist` | Done | `services/playlist.py`, `services/validation.py`, `mcp/tools.py` |
| #65 | Playlist analysis | Done | `analyse_playlist()`, `PlaylistAnalysis` |
| #66 | Seeded-path and analysis tests | Done | `test_playlist_proposals.py`, `test_playlist_creation.py`, `test_playlist_analysis.py`, `test_validation.py` |
| #69 | `video-to-playlist` skill | Done | `skills/video-to-playlist/SKILL.md` |
| #70 | SK-05 end-to-end test | Done | `tests/e2e/test_video_to_playlist.py` (9 tests) |
| #76 | Dependency pins | Done | `constraints.txt` in `ci.yml` and `live.yml` |
| #75 | Coverage in CI | Done; 85% threshold approved 2026-12-04 | 91.05% line + branch in hosted CI |
| #77 | TQ-04 and security gap review | Done; defect D-05 fixed (#98) | `tests/unit/test_security_gaps.py`, `tests/e2e/test_strict_arguments.py` |
| #73 | ADR-0014 demo client (OD-02) | Accepted 2026-12-04 | `scripts/demo_client.py`, `tests/e2e/test_demo_client.py` |
| #74 | CI plan and results | Done | `docs/testing/ci-plan.md` (53 real runs) |
| #71 | Skill evaluations | Done, all PASS | `docs/testing/README.md`, nine rows dated 2026-12-03 |
| #78 | Stage 4 readiness | Automated preparation done; manual evidence not run | second-machine check, seven-day re-authorisation, and ongoing weekly live runs |
| #72 | Brain notes and traceability | Done | this note, [[brain/projects/youtube-mcp/stage-3-ai-session]], [[docs/traceability]] |
| #79 | Stage 3 review note | Accepted by Shashank Peddi (`vicky150612`) on 2026-12-04 | [[brain/projects/youtube-mcp/stage-3-review]] |
| #67 | Release v0.3.0 | Changelog prepared; tag after submission merges to `main` | `CHANGELOG.md` |

| - | Testing document and defect log | Done 2026-12-04 | [[docs/testing]] (test cases TC-01 to TC-43, results), [[docs/defects]] (D-01 to D-07) |

Tests: 646 collected (448 unit, 138 integration, 60 e2e); 645 passed and
1 platform-specific test skipped on 2026-12-04.

## Follow-ups

- Done 2026-12-04: D-05, D-06 and D-07 are fixed; D-07 was merged in PR #102.
  The Stage 3 ADRs and coverage threshold were approved by Shashank Peddi
  (`vicky150612`); the Stage 3 review note was accepted by the same approver.
- Stage 4 evidence: perform the second-machine `local-check`, the real
  seven-day re-authorisation check, continue logging weekly live smoke runs,
  and rehearse the demo. These checks are recorded as not run until performed.
- Create tag `v0.3.0` from `main` after the approved submission is merged.

## Related notes

- [[brain/archive/stage-2]] (previous stage)
- [[brain/projects/youtube-mcp/overview]]
- [[brain/projects/youtube-mcp/stage-3-review]]
- [[brain/projects/youtube-mcp/playlist-confirmation-safety]]
- [[brain/resources/mcp/tool-argument-types]]
