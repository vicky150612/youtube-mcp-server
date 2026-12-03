---
title: Stage 3 deliverables and progress
created: 2026-12-03
source:
  - "SDLC_and_Workflow.pdf section 7 (Stage 3 - testing and CI), as summarised in docs/development-plan.md"
  - "GitHub issues #63 to #79 (read 2026-12-03)"
  - "Stage 3 working tree on stage-3-plan, 2026-12-03 (uncommitted)"
requirements: [SK-05, FR-05, FR-01, TQ-01, TQ-02, TQ-03, TQ-04, TQ-05, TQ-06, TQ-07, TQ-08, NFR-08, SE-03, SE-05, SB-01, SB-02]
issues: [63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79]
---

# Stage 3 deliverables and progress

## Stage 3 acceptance criteria

The Stage 3 goal in [[docs/development-plan]]: a continuous testing and CI
plan with results, the `video-to-playlist` skill (SK-05) with test results, a
defect log with regression tests, and the Stage 3 review note. Tag `v0.3.0`
at the end.

## Deliverables (status 2026-12-03; all uncommitted, awaiting PRs and review)

| Issue | Deliverable | Status | Evidence |
| --- | --- | --- | --- |
| #63 | ADR-0012 seeded proposals | Proposed | `docs/adr/0012-seeded-playlist-proposals.md` |
| #68 | ADR-0013 summary source (OD-04) | Proposed | `docs/adr/0013-video-summary-source.md` |
| #64 | `seed_video_ids` on `propose_playlist` | Done | `services/playlist.py`, `services/validation.py`, `mcp/tools.py` |
| #65 | Playlist analysis | Done | `analyse_playlist()`, `PlaylistAnalysis` |
| #66 | Seeded-path and analysis tests | Done | `test_playlist_proposals.py`, `test_playlist_creation.py`, `test_playlist_analysis.py`, `test_validation.py` |
| #69 | `video-to-playlist` skill | Done | `skills/video-to-playlist/SKILL.md` |
| #70 | SK-05 end-to-end test | Done | `tests/e2e/test_video_to_playlist.py` (9 tests) |
| #76 | Dependency pins | Done | `constraints.txt` in `ci.yml` and `live.yml` |
| #75 | Coverage in CI | Done; threshold 85% proposed | measured 90.0% line + branch |
| #77 | TQ-04 and security gap review | Done; defect D-05 fixed | `tests/unit/test_security_gaps.py`, `tests/e2e/test_strict_arguments.py` |
| #73 | ADR-0014 demo client (OD-02) | Proposed | `scripts/demo_client.py`, `tests/e2e/test_demo_client.py` |
| #74 | CI plan and results | Done | `docs/testing/ci-plan.md` (53 real runs) |
| #71 | Skill evaluations | Done, all PASS | `docs/testing/README.md`, nine rows dated 2026-12-03 |
| #78 | Stage 4 readiness | Partly done | second machine, 7-day re-authorisation and weekly live rows open |
| #72 | Brain notes and traceability | Done | this note, [[brain/projects/youtube-mcp/stage-3-ai-session]], [[docs/traceability]] |
| #79 | Stage 3 review note | Drafted; team to agree | [[docs/stage-reviews/stage-3-review]] |
| #67 | Release v0.3.0 | Next: changelog only | the `v0.3.0` tag is for the team after merge |

Tests: 643 passed, 1 skipped, against 563 at the start of the stage.

## Follow-ups

- Team review of ADRs 0012 to 0014 and of the 85% coverage threshold.
- Open a GitHub `defect` issue for D-05 and link it in the defect log.
- Fill in the open #78 rows. Ingest a note on which desktop clients support
  form elicitation (an ADR-0014 TODO).
- Open an issue to improve `brain_search.py` ranking (SK-03 finding: short, exact notes rank below long ones).
- Tag `v0.3.0` on `main` after the Stage 3 PRs merge.

## Related notes

- [[brain/archive/stage-2]] (previous stage)
- [[brain/projects/youtube-mcp/overview]]
- [[brain/projects/youtube-mcp/playlist-confirmation-safety]]
- [[brain/resources/mcp/tool-argument-types]]
