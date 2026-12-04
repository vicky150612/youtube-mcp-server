---
title: Stage 3 and SK-05 AI session
created: 2026-12-03
source: "AI coding-assistant session run by ChadDadChag on 2026-12-03; repository at 5733a6a plus the uncommitted stage-3-plan working tree"
requirements: [AIP-03, SK-05, FR-05, TQ-04, TQ-05, TQ-07, NFR-04, NFR-08]
issues: [63, 64, 65, 66, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 67]
type: ai-session
---

# Stage 3 and SK-05 AI session

**Goal.** Work through all seventeen open Stage 3 issues (#63 to #79) in
dependency order, with local changes only and no git operations. Log each
issue in `CURRENT_ISSUE.md`, and zip a snapshot after each one for the team.

**Order used.** ADRs first (#63, #68), then the seeded proposal (#64), the
analysis (#65) and their tests (#66), then the skill (#69) and its end-to-end
test (#70). CI work came next: pins (#76) before coverage (#75), because both
edit `ci.yml`; then the negative-test review (#77), the demo-client ADR
(#73) and the CI plan (#74). Last came the evaluations (#71), readiness
(#78), the Brain (#72), the review note (#79) and the changelog (#67).

**What worked.**
- Agreeing the `seed_video_ids` interface in ADR-0012 first made #64, #69
  and #70 straightforward. Putting the seeds inside `PlaylistConstraints`
  made the existing digest cover them for free.
- Probing the running server instead of reading code found defect D-05. The
  MCP SDK's Pydantic layer coerced `"yes"` to `true` for
  `allow_unknown_language` before the project's strict validation ran
  ([[brain/resources/mcp/tool-argument-types]]).
- Reading real GitHub Actions history (`gh run list`/`view`) gave the CI plan
  real results: 53 runs and the failing gate of each failure.
- Following `SKILL.md` step by step over a real stdio server, as the
  evaluation, showed what the user actually sees in the confirmation
  question.

**What failed or needed correction.**
- Python's `write_text` on Windows wrote CRLF line endings. Later edits kept
  each file's original endings, and the snapshot zips store LF like the Git
  index; the first two zips were rewritten.
- Several first-draft test expectations were wrong while the code was right:
  name tie order, a too-large language target, and FR-01 making two search
  calls rather than one. Each was rechecked against the fixtures before the
  test was fixed.
- A first draft of the ADR index claimed every open decision now had an ADR.
  OD-03 is not referenced anywhere, so the claim was narrowed.
- The CI failure count was first mis-tallied (10 whitespace failures and a
  "double failure"). A recount from the run list corrected it to 9.
- `brain_search.py` ranked [[brain/resources/youtube-api/quota-buckets]] 8th
  for a `search.list` question. Adding the method names to the note raised its
  score (5.26 to 6.36) but not its rank, so the ranking in `brain_search.py`
  needs a follow-up. The skill's index walk still finds the note.

**Limits.** Nothing needing a person or credentials was done: the second
machine's `local-check`, the 7-day re-authorisation, the weekly live runs,
GitHub issues, PRs, review and the `v0.3.0` tag.

**State at capture (2026-12-03).** The Stage 3 changes had not yet merged.
ADRs 0012 to 0014 and the coverage threshold were proposals at that time.

**Outcome (2026-12-04).** The team merged the work issue by issue in PRs
#81 to #97 with green CI. The findings became `defect` issues #98 to #100
(D-05 to D-07), and the testing, defect and review documents were finalised
([[brain/projects/youtube-mcp/stage-3-review]]).

**Submission follow-up (2026-12-04).** PR #102 fixed D-07 and passed CI.
Shashank Peddi (`vicky150612`) accepted ADRs 0012 to 0014, the 85% coverage
threshold, and the Stage 3 review. The live demo, second-machine check, and
seven-day re-authorisation check remain evidence to collect; they are not
reported as completed.

[[brain/projects/youtube-mcp/stage-3]]
