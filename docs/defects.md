# Defect Log

Defects found in the product, tests, skills or documentation, each with its
fix and regression test (TQ-08). Every defect has a GitHub issue labelled
[`defect`](https://github.com/vicky150612/youtube-mcp-server/issues?q=label%3Adefect).
D-01 to D-04 were found and fixed before the label existed, in Stages 1 and 2,
and are recorded here only.

How to log a defect:

1. Open a GitHub issue labelled `defect` with how it was found, the expected
   and actual behaviour, and the requirement IDs.
2. Fix it in a task branch, add a regression test that fails before the fix,
   and close the issue from the PR (`Closes #n`).
3. Add a row below with the issue, the fixing PR and the test.

| ID | Found | Issue | Defect | Fix | Regression test | Status |
| --- | --- | --- | --- | --- | --- | --- |
| D-01 | 2026-11-29 | - | CI failed on every run since PR #26: unpinned ruff rules | Pinned `[tool.ruff.lint] select` | CI lint step | Fixed |
| D-02 | 2026-11-29 | - | MCP tools returned no structured content with `mcp` 2.3.0 (`-> dict`) | Return `dict[str, Any]` | `scripts/smoke_mcp.py` in CI; `tests/e2e/test_server.py` | Fixed |
| D-03 | 2026-12-02 | - | `LiveProvider.get_library()` read without limits and never set `Library.truncated`, despite ADR-0003 and the plan; the field did not exist, and services read it with `getattr` | Added the field and the four limit constants, capped paging, and a 58-unit pre-check (PR #49) | `tests/integration/test_live_library.py::test_large_library_stops_at_read_limits_and_sets_truncated`, `::test_library_pre_check_rejects_before_any_request` | Fixed |
| D-04 | 2026-12-02 | - | `local-check` reported 3 steps instead of the 5 that SK-04 requires, and had no FAIL-path test | Rewrote `scripts/local_check.py` with five reported steps (PR #49) | `tests/unit/test_local_check.py` | Fixed |
| D-05 | 2026-12-03 | #98 | MCP tool arguments were coerced by the SDK before validation: `n="5"`, `n=true` and `total_duration_s=600.0` were accepted, and `allow_unknown_language="yes"` (or `"on"`, `1`) opted in to unknown-language videos, bypassing `validation.playlist_constraints` (found in the #77 review) | `StrictInt` and `StrictBool` argument types in `mcp/tools.py` (PR #90) | `tests/e2e/test_strict_arguments.py` | Fixed |
| D-06 | 2026-12-03 | #99 | The playlist confirmation question showed "Estimated quota: 200 units" for three videos, while `docs/api/tools.md` gives 203: it left out the three `channels.list` reads (found in the SK-05 evaluation, #71) | The question shows the total and the split: "203 units (200 for writes, 3 for account checks)" | `tests/unit/test_security_gaps.py::test_question_quota_matches_documented_creation_cost` | Fixed |
| D-07 | 2026-12-03 | #100 | `brain_search.py` ranked the note that answers a `search.list` quota question 8th, because raw term counts favour long notes (found in the SK-03 evaluation, #71) | BM25-style scoring normalises for note length, saturates repeated terms and keeps deterministic path tie-breaking | `tests/unit/test_brain_search.py::test_short_exact_note_beats_long_partial_matches` | Fixed locally; PR pending |

## Summary

| Stage | Found | Fixed | Open |
| --- | --- | --- | --- |
| 1 | 2 | 2 | 0 |
| 2 | 2 | 2 | 0 |
| 3 | 3 | 2 | 1 (D-07, does not affect the MCP server) |
