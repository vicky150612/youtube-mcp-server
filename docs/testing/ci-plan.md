# Continuous Testing and CI Plan

What runs where and when, which checks gate a merge, how much live quota CI
may spend, and the results of real runs. Requirements: TQ-05 (CI on fixtures,
separate live workflow), NFR-08 (deterministic CI), TQ-01 to TQ-04 and TQ-06
(the suites CI runs), and the Stage 3 deliverable in `docs/development-plan.md`.
How to run each command locally is in [README.md](README.md).

## What runs where and when

| Where | Trigger | Network and secrets | Runs | Purpose |
| --- | --- | --- | --- | --- |
| Developer machine | before every push and PR (team practice) | none; fixture mode | `python scripts/local_check.py` (build, tests, fixture server, one tool call), `ruff check .`, `python scripts/validate_docs.py` | catch failures before CI; SK-04 |
| `ci.yml` "Fixture CI" | every pull request; every push to `main` | no YouTube access, no secrets | the gates below | merge gate (TQ-05, NFR-08) |
| `live.yml` "Weekly public YouTube API smoke" | Mondays 10:18 UTC; manual `workflow_dispatch` | `YOUTUBE_LIVE_SMOKE_API_KEY` (API key restricted to the YouTube Data API); no OAuth, no writes | `scripts/live_smoke.py`: one search and one `videos.list` | detect API or key drift without touching user data |
| Release | end of each stage, after the stage PR merges | - | tag `vX.Y.0` on `main`, `CHANGELOG.md` section | SDLC release rule |

`ci.yml` has `permissions: contents: read`. `live.yml` has the same, a
5-minute timeout, and a concurrency group so two live runs never overlap.

## Gates in `ci.yml`

Every step must pass. They run in this order on `ubuntu-latest` with
Python 3.12:

| # | Step | Fails when | Requirement |
| --- | --- | --- | --- |
| 1 | `pip install -c constraints.txt -e '.[dev]'` | a pinned version is missing or conflicts with `pyproject.toml` | NFR-08 (#76) |
| 2 | `python -m build` | the sdist or wheel cannot be built | SK-04 step 1 |
| 3 | `ruff check .` | a lint error under the pinned rule set | D-01 |
| 4 | `git diff-tree --root -m --check HEAD` | the commit adds trailing whitespace or CRLF line endings | `.gitattributes` |
| 5 | `pytest -q --cov` | any unit, integration or end-to-end test fails, or line + branch coverage falls below the approved `fail_under` threshold (85%) | TQ-01 to TQ-04, TQ-06 (#75) |
| 6 | upload `coverage-report` | never gates; runs even after a failure | #75 |
| 7 | `python scripts/smoke_mcp.py` | the stdio server does not start or `get_video_details` fails over MCP | NFR-09, D-02 |
| 8 | `python scripts/validate_docs.py` | Brain metadata, wikilinks, local links or `SKILL.md` frontmatter are broken | SB-01, SK-01 to SK-05 |
| 9 | gitleaks history scan | a secret pattern appears anywhere in Git history | NFR-05 |

A pull request merges only when CI is green **and** at least one other team
member has reviewed it (`AGENTS.md`). Branch protection on `main` would
enforce both; until it is enabled, reviewers check the CI status by hand.

## Determinism rules (NFR-08)

- CI never calls YouTube. Services run against `FixtureProvider` and
  synthetic `tests/fixtures/provider.json`; `LiveProvider` is tested with
  `httpx.MockTransport`.
- Time comes from `FakeClock`, never the wall clock, in tests.
- Dependency versions are pinned by `constraints.txt`; ruff's rule set is
  pinned in `pyproject.toml`.
- Over-budget and unknown-cost workflows are asserted to make zero provider
  calls (TQ-06).

## Live quota budget

The Google project has 10,000 general units and 100 searches a day, reset at
midnight Pacific ([ADR-0003](../adr/0003-quota-and-cache.md),
[ADR-0011](../adr/0011-candidate-retrieval-under-search-budget.md)).

| Consumer | Cap | Share of one day |
| --- | --- | --- |
| `live.yml`, per run | `LIVE_GENERAL_CAP=200` general units, `LIVE_SEARCH_CAP=2` searches (uses 1 search + 1 `videos.list`) | at most 2% general, 2% search |
| `live.yml`, per week | one scheduled run, plus manual runs only when needed | same as one run |
| Development and demo | everything else | about 98% |

The caps are the limits of the `QuotaManager` that `scripts/live_smoke.py`
creates, so each request is checked against them before it is sent
(`videos_insert=0`, so no upload is possible). Raise
them only in a reviewed PR. No CI job uses OAuth or writes to YouTube.

## Results

### Summary of real runs (from GitHub Actions, read 2026-12-03)

| Workflow | Period | Runs | Passed | Failed |
| --- | --- | --- | --- | --- |
| Fixture CI (`ci.yml`) | 2026-11-28 to 2026-12-03 | 51 | 36 | 15 |
| Live smoke (`live.yml`) | 2026-11-30 to 2026-12-03 | 2 | 1 | 1 |

Failures of Fixture CI by gate:

| Gate | Failed runs | Cause and fix |
| --- | --- | --- |
| ruff | 4 (2026-11-28 to 2026-11-29) | unpinned ruff rules; fixed by pinning `select` (D-01) |
| whitespace (`git diff-tree --check`) | 9 (2026-11-29: PRs #34, #37, #42, #45 and their merges, and commit `02fdfaf`) | whitespace errors in the commits; `.gitattributes` (LF in the index) was added on 2026-12-03 (`a4c43af`) |
| gitleaks | 2 (2026-11-29, commit `303fe99`) | a flagged pattern in history; the repository now has `.gitleaksignore` and later runs pass |

### Dated runs

| Date | Workflow | Trigger | Commit | Result |
| --- | --- | --- | --- | --- |
| 2026-11-30 | live.yml | schedule | `2f87586` | FAIL: secret `YOUTUBE_LIVE_SMOKE_API_KEY` missing |
| 2026-12-02 | ci.yml | PR #49 / merge | `457a7dc` / `de4e887` | PASS / PASS |
| 2026-12-02 | ci.yml | PR #61 / merge | `765f288` / `a44f8d0` | PASS / PASS |
| 2026-12-03 | ci.yml | PR #62 / merge | `c29a48b` / `e4a3da5` | PASS / PASS |
| 2026-12-03 | live.yml | `workflow_dispatch` | `e4a3da5` | PASS: live search and public metadata retrieval |
| 2026-12-03 | ci.yml | PR #80 / merge | `5733a6a` / `07cf3ed` | PASS / PASS |
| 2026-12-03 | local (Windows 11, Python 3.12.7) | Stage 3 working tree (#63 to #77) | before the PRs | PASS: 643 tests passed, 1 skipped; coverage 90.0% (measured at #75); ruff, docs and Brain audit clean |
| 2026-12-03 | ci.yml | PRs #81 to #97 / each merge | `fa9a758` (last merge in this series) | PASS / PASS on all 17; coverage 91.05% line + branch (threshold 85%) |
| 2026-12-04 | ci.yml | PR #101 and merge | `c699757` / `8b775ef` | PASS / PASS |
| 2026-12-04 | ci.yml | PR #102 and merge | `241208b` / `90e60cb` | PASS / PASS |

The constraints file and coverage gate ran successfully in the Stage 3 CI
workflow. The latest `main` run recorded here passed on 2026-12-04. Add each
subsequent weekly live run to the live-smoke results.

## Changing this plan

Change a gate, a cap or a pin only in a reviewed PR, and update this file and
[README.md](README.md) in the same PR.
