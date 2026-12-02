---
name: local-check
description: >-
  Confirm YouTube MCP works on a team member's machine: build the package, run
  the automated tests, start the local MCP server in fixture mode, invoke one
  read-only tool, and report PASS/FAIL for each step. Use when someone asks
  whether the project works locally, after setup, before opening a PR, or
  before a stage submission or demo.
---

# Local check

Implements SRS requirement SK-04 (`SDLC_and_Workflow.pdf` section 3). The
read-only tool and the quota-free fixture mode it relies on are described in
[[brain/resources/youtube-api/api-methods]] and
[[brain/resources/youtube-api/quota-buckets]]; the team practice of running it
before each PR is in [[brain/areas/engineering/review-and-branching]].

## Preconditions

- Run from the repository root.
- Python 3.12 virtual environment with the dev extra installed:
  `python -m pip install -e ".[dev]"` (see `README.md` for creating and
  activating `.venv`). If `python --version` is not 3.12, stop and report
  that as the failure instead of running the steps.
- No Google credentials, API key or network access to YouTube are needed. Do
  not set `YOUTUBE_*` variables for this check, and never paste secrets into
  the conversation.

## Steps

Run `python scripts/local_check.py`. It performs and reports:

| Step | What runs | PASS means |
| --- | --- | --- |
| 1. Build | `python -m build --outdir <temp dir>` | sdist and wheel build |
| 2. Automated tests | `python -m pytest -q` | the whole suite passes offline |
| 3. Start local server | `python -m youtube_mcp.server --fixtures tests/fixtures/provider.json` over stdio, MCP handshake and `tools/list` | the server starts and lists `get_video_details` |
| 4. Invoke read-only tool | `get_video_details(video_ref="Fixture0001")` | an `ok` envelope for the fixture video; no writes, no quota |
| 5. Report | prints one line per step and the overall result | every step is PASS |

Exit code 0 means all steps passed. A failed step does not stop later
independent steps (1 and 2 always run); step 4 is SKIP when step 3 fails.
`--skip-tests` marks step 2 SKIP and the overall result FAIL, for quick
reruns only.

## Report to the user

Copy the five report lines verbatim, then:

- For each FAIL, give the step's detail line and the most likely cause:
  - Build: missing `build` package or a broken `pyproject.toml`; reinstall the
    dev extra.
  - Tests: name the failing tests (rerun `python -m pytest -q -x` for the
    first failure) and do not "fix" tests just to make the check pass.
  - Start server: a wrong Python version, a missing dependency, or an
    unreadable fixture file; the server's stderr is printed above the report.
  - Invoke tool: the envelope's `error.code` and `next_action`.
- State the date, OS and Python version.
- Before a stage submission, add a dated row to the skill evaluation table in
  `docs/testing/README.md` (TQ-07).

## Evaluation

Passes when (1) a clean checkout reports PASS for all five steps, and (2) a
deliberately broken step is reported as FAIL, for example
`python scripts/local_check.py --skip-tests --fixtures tests/fixtures/missing.json`
must show step 3 FAIL, step 4 SKIP and overall FAIL. `tests/unit/test_local_check.py`
and `tests/integration/test_local_check_server.py` check both cases in CI.
