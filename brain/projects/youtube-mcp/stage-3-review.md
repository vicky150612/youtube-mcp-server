---
title: Stage 3 review
created: 2026-12-03
source:
  - "SDLC_and_Workflow.pdf section 7 (Stage 3 - Testing and CI) and SB-2"
  - "GitHub issues #63 to #79 and #98 to #100; PRs #81 to #97 and #102 (read 2026-12-04)"
  - "GitHub Actions runs of ci.yml and live.yml on main, 2026-12-03 and 2026-12-04"
requirements: [SB-02, SK-05, TQ-01, TQ-02, TQ-03, TQ-04, TQ-05, TQ-06, TQ-07, TQ-08, NFR-08, SE-05]
issues: [63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 98, 99, 100]
---

# Stage 3 review

**Date:** 2026-12-03, updated 2026-12-04 after the Stage 3 PRs merged and the
follow-up approval was recorded.
**Scope:** the Stage 3 deliverables (SDLC section 7 and the team's Stage 3
brief): the local test suite (unit, integration, system, negative and
security), the testing document, the `video-to-playlist` skill with its test
results, the defect log with regression tests, the updated traceability
matrix, and this review note in the Brain (SB-02).
**Prepared by:** ChadDadChag, with an AI-assisted session
([[brain/projects/youtube-mcp/stage-3-ai-session]]). **Accepted by:** Shashank
Peddi (`vicky150612`), 2026-12-04. This records Shashank's approval and does
not assert approval by other team members. The progress tracker is
[[brain/projects/youtube-mcp/stage-3]].

## Deliverables

| Deliverable | Where | Result |
| --- | --- | --- |
| Local automated test suite | `tests/` | 646 collected: 448 unit, 138 integration, 60 system (e2e over MCP stdio); current run 645 passed and 1 platform-specific skip |
| Testing plan, test cases, results, skill evaluations | [[docs/testing]] | Plan per level, 43 numbered test cases mapped to tests, dated results from hosted CI and local runs, Stage 3 skill evaluations |
| `video-to-playlist` skill with test results | `skills/video-to-playlist/SKILL.md` | All five steps; 9 end-to-end tests pass; evaluations recorded. Server support: seeded proposals (ADR-0012), playlist analysis, metadata-only summary (ADR-0013) |
| Defect log with regression tests | [[docs/defects]] and the `defect` label | D-01 to D-07; D-05 to D-07 have issues #98 to #100; all seven fixed with regression tests; D-07 fix merged in PR #102 |
| Traceability | [[docs/traceability]] | SK-05, FR-05, TQ and NFR rows link issues, PRs #81 to #97 and tests |
| CI plan and results | `docs/testing/ci-plan.md` | Gates, determinism rules, live budget and dated results |
| Supporting work | ADR-0014, `scripts/demo_client.py`, `constraints.txt`, coverage gate | Demo client chosen (OD-02); pins in both workflows; 91.05% coverage in hosted CI; threshold approved 2026-12-04 |

## What worked

- **Decide first, then build.** ADR-0012 fixed the `seed_video_ids` contract
  that the service, the skill and the e2e test all used. Seeds sit inside
  `PlaylistConstraints`, so the existing digest covered them and the
  confirmation binding needed no change.
- **The safety design held under new input.** Seeded proposals with a
  prompt-injection title still needed explicit elicitation, and creation
  stayed private. No new write path was added.
- **Testing the running system found real defects.** Calling the tools over
  MCP with wrong JSON types showed the SDK coerced `"yes"` to `true` (D-05),
  and running the skill showed the confirmation question understated the
  quota (D-06).
- **Small PRs, one per issue.** Issues #63 to #79 each landed in their own PR
  (#81 to #97) with green CI.
- **Real CI history.** The CI plan's results come from GitHub Actions runs;
  every CI failure so far came from three gates: ruff, whitespace and
  gitleaks.

## What did not work

1. **Strict validation was weaker than documented.** `validation._int`
   rejects bools and strings, but the MCP layer received already-coerced
   values (D-05). Validator unit tests could not catch it; only an MCP-level
   test could.
2. **No PR was reviewed.** PRs #81 to #97 were merged without a GitHub
   review, against the SDLC rule and `AGENTS.md`.
3. **Search quality in the Brain.** At the time of this review,
   `brain_search.py` ranked the note that answers a quota question 8th
   (D-07); PR #102 subsequently fixed the ranking.
4. **Docs drifted after merge.** Notes written before the PRs still said
   "uncommitted" and referenced a deleted `CURRENT_ISSUE.md`, and a copy of
   the Stage 2 note was left in `projects/`. Fixed on 2026-12-04.
5. **Some readiness work cannot be automated.** The second machine's
   `local-check` and the 7-day re-authorisation check depend on people and
   calendar time (#78).
6. **Decisions were awaiting approval at the time of this review.** ADRs
   0012 to 0014 and the 85% coverage threshold were subsequently approved by
   Shashank Peddi on 2026-12-04.

## What to change

- **MCP-level negative tests for every new parameter**, not only validator
  unit tests; use `StrictInt` and `StrictBool`
  ([[brain/resources/mcp/tool-argument-types]]).
- **A second-member review on every PR before merge**
  ([[brain/areas/engineering/review-and-branching]]).
- **Open a `defect` issue the moment a finding appears**, and update the
  tracker notes in the same PR as the work.
- **Record approval of ADRs 0012 to 0014 and the coverage threshold** before
  the `v0.3.0` tag. Completed by Shashank Peddi on 2026-12-04.
- **Book the readiness checks:** authorise on day 0 and check on day 8, a
  second machine's `local-check`, and a weekly look at `live.yml`.

## Verification

| Check | Result |
| --- | --- |
| Hosted CI (`ci.yml`) on PRs #81 to #97 and every merge | PASS; coverage 91.05% line + branch (threshold 85%) |
| Hosted CI (`ci.yml`) on PR #102 and merge to `main` (2026-12-04) | PASS |
| `live.yml` manual run, 2026-12-03 | PASS |
| `python -m pytest -q` (2026-12-04, Windows, Python 3.12.4) | PASS: 645 passed, 1 skipped (platform-specific token-store test) |
| `ruff check .`, `validate_docs.py`, `brain_audit.py` | PASS, 0 errors, 0 warnings |
| `python scripts/local_check.py` | PASS, all five steps |

## Approval and follow-up status (2026-12-04)

- Shashank Peddi (`vicky150612`) accepted this Stage 3 review, ADRs 0012 to
  0014, and the 85% line-plus-branch coverage threshold.
- D-07 was fixed in PR #102. The regression test
  `tests/unit/test_brain_search.py::test_short_exact_note_beats_long_partial_matches`
  passes in the current suite.
- PRs #81 to #97 were merged without recorded reviews. This historical
  process deviation is retained accurately; future PRs still require an
  independent human approval before merge.
- Stage 4's live demonstration, second-machine check, and seven-day
  re-authorisation check are separate manual evidence and have not been
  reported as passed here.

## Related notes

- [[brain/projects/youtube-mcp/stage-3]]
- [[brain/archive/stage-2]] (previous stage)
- [[docs/stage-reviews/stage-2-review]]
