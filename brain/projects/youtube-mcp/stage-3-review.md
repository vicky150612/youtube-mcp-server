# Stage 3 review

**Date:** 2026-12-03
**Scope:** Stage 3 deliverables from `docs/development-plan.md` (issues #63 to
#79): the continuous testing and CI plan with results, the
`video-to-playlist` skill (SK-05) with test results, the defect log with
regression tests, and this review note (SB-02).
**Prepared by:** ChadDadChag, with an AI-assisted implementation
([[brain/projects/youtube-mcp/stage-3-ai-session]]). The review note is meant
to be written together, so the team should amend and agree it before merge.
Every change is uncommitted and needs human review.

## Deliverables

| Deliverable | Result |
| --- | --- |
| SK-05 server support (#63, #64, #65, #66) | ADR-0012; optional `seed_video_ids` on `propose_playlist` (one `videos.list`, 2 G, no search, unusable seeds in `skipped_seeds`); a deterministic `analysis` in the proposal and create results; unit and integration tests for validation, the seeded path and the analysis |
| SK-05 skill (#68, #69, #70) | ADR-0013 (metadata-only summary, OD-04); `skills/video-to-playlist/SKILL.md`; `tests/e2e/test_video_to_playlist.py` drives all five steps through an MCP client: accept, decline, no elicitation, injection title and over budget |
| CI plan and results (#74, #75, #76) | [ci-plan.md](../testing/ci-plan.md) with the gates, the live budget and 53 real runs; `constraints.txt` used by both workflows; coverage gate (90.0% line + branch measured, 85% proposed) with an uploaded report |
| Negative and security tests (#77) | gap review recorded in [testing/README.md](../testing/README.md#negative-and-security-test-review-tq-04-77); 23 tests added; **defect D-05** found and fixed |
| Demo client (#73) | ADR-0014 (OD-02); `scripts/demo_client.py` on the official SDK, with tests |
| Skill evaluations (#71) | SK-01 to SK-05 re-run and recorded with dated rows on 2026-12-03; all PASS, with one search-ranking finding |
| Brain and traceability (#72) | Stage 3 project and AI-session notes; Stage 2 archived; a new resource note on strict argument types; traceability rows for SK-05 and the TQ requirements |
| Stage 4 readiness (#78) | procedures and tables in place; this machine's `local-check` passes. The second machine, the 7-day re-authorisation and the weekly live runs are open |

## What worked

- **Decide first, then build.** Writing ADR-0012 before the code fixed the
  `seed_video_ids` contract that the service, the skill and the e2e test all
  used. Seeds inside `PlaylistConstraints` were covered by the existing
  digest, so the confirmation binding needed no change.
- **The safety design held under new input.** Seeded proposals with a
  prompt-injection title still needed explicit elicitation, and creation
  stayed private. No new write path was added.
- **Testing the running system found a real defect.** Calling the tools with
  wrong JSON types showed that the SDK coerced `"yes"` to `true` before the
  project's strict validation ran (D-05).
- **Real CI history.** The CI plan's results come from GitHub Actions runs,
  not from intentions. They show that every CI failure so far came from three
  gates: ruff, whitespace and gitleaks.

## What did not work

1. **Strict validation was weaker than documented.** `validation._int`
   rejects bools and strings, but the MCP layer received already-coerced
   values, so that rule was never exercised over MCP (D-05). Unit tests of the
   validator could not catch it; only an MCP-level test could.
2. **Search quality in the Brain.** `brain_search.py` ranked the note that
   answers a quota question 8th. Adding the method names raised the note's
   score but not its rank.
3. **Small inconsistencies remain.** The confirmation question shows "Estimated
   quota: 200 units" for three videos, while `tools.md` gives 203, because the
   question counts only the inserts.
4. **Some readiness work cannot be automated.** The second machine, the 7-day
   re-authorisation and the weekly live runs depend on people and calendar
   time, so #78 stays open.
5. **ADRs are still Proposed.** ADRs 0012 to 0014 and the coverage threshold
   need team agreement. The review note itself was drafted by one member.

## What to change

- **MCP-level negative tests for every new parameter**, not only validator
  unit tests. Use `StrictInt` and `StrictBool` for scalar tool arguments
  ([[brain/resources/mcp/tool-argument-types]]).
- **Open GitHub issues for findings at once:** D-05 (`defect`), the
  `brain_search.py` ranking, and the confirmation-quota wording.
- **Split the Stage 3 work into small PRs** that follow the issue order in
  `CURRENT_ISSUE.md`, each with `Closes #n` and a second-member review
  ([[brain/areas/engineering/review-and-branching]]).
- **Book the readiness checks in the calendar:** authorise on day 0 and
  check on day 8, a second machine's `local-check`, and a weekly look at
  `live.yml`.
- **Agree the coverage threshold** after the first CI run on Linux; Windows
  and Linux numbers may differ slightly.

## Verification (2026-12-03, Windows 11, Python 3.12.7)

| Check | Result |
| --- | --- |
| `python -m pip install --dry-run -c constraints.txt -e ".[dev]"` | PASS (pins resolve) |
| `ruff check .` | PASS |
| `python -m pytest -q` | PASS: 643 passed, 1 skipped (445 unit, 138 integration, 60 e2e; Stage 2 ended at 416, 121 and 26) |
| `python -m pytest --cov` | PASS: 90.0% line + branch, threshold 85% |
| `python scripts/validate_docs.py` | PASS |
| `python scripts/brain_audit.py` | PASS, 0 errors, 0 warnings |
| `python scripts/local_check.py` | PASS, all five steps |
| Hosted CI with the new pins and coverage step | Not yet run: the work is uncommitted |

## Dated skill evaluations (TQ-07)

Recorded in [docs/testing/README.md](../testing/README.md#skill-evaluations-tq-07)
for SK-01 to SK-05 on 2026-12-03.
