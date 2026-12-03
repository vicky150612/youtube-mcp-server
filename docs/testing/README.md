# Testing and Skill Evaluations

Test documentation for TQ-01 to TQ-08, including the dated Agent Skill
evaluation record that TQ-07 requires before every stage submission and the
defect log for TQ-08.

## How to run

From the repository root, in the Python 3.12 virtual environment:

| Command | What it checks |
| --- | --- |
| `python -m pytest -q` | the whole suite, offline |
| `python -m pytest -m unit` / `-m integration` / `-m e2e` | one layer (markers come from the directory) |
| `python -m pytest -q --cov` | the suite with line and branch coverage; fails under the threshold |
| `ruff check .` | lint with the pinned rule set |
| `python scripts/validate_docs.py` | Brain note metadata, wikilinks, local links, `SKILL.md` frontmatter |
| `python scripts/brain_audit.py` | Brain duplicates, orphans and PARA placement (used by `brain-refine`) |
| `python scripts/local_check.py` | the five-step `local-check` report |

CI (`.github/workflows/ci.yml`) runs build, ruff, a whitespace check, pytest
with coverage, the MCP smoke script, docs validation and a gitleaks history
scan on every PR, after installing the pinned versions in `constraints.txt`.

## Coverage (#75)

CI runs `pytest --cov` with line and branch coverage of `src/youtube_mcp`
(settings in `[tool.coverage.*]` in `pyproject.toml`) and fails below the
threshold. The terminal report is in the job log; `coverage.xml` and the HTML
report are uploaded as the `coverage-report` artifact (kept 14 days).

| Date | Total (line + branch) | Threshold | Lowest modules |
| --- | --- | --- | --- |
| 2026-12-03 | 90.0% (611 tests, local, Windows) | 85% (proposed; agree in review) | `server.py` 33% (stdio entry point runs in a subprocess, not measured), `auth/tokens.py` 28% (OS keyring), `providers/live.py` 76% |
The weekly `live.yml` workflow is the only one that calls YouTube; it is capped
at 200 general units and 2 searches.

The CI plan (what runs where and when, the gates, the live quota budget and
dated results of real runs) is in [ci-plan.md](ci-plan.md).

## Dependency pins

`constraints.txt` (#76, NFR-08) fixes the exact version of every package that
`ci.yml` and `live.yml` install, so a new upstream release (for example an
`mcp` 3.x) cannot change a CI result without a reviewed PR. It only pins
versions; `pyproject.toml` still decides what is installed and the allowed
ranges. Install with `python -m pip install -c constraints.txt -e ".[dev]"`.

Update procedure (in a task branch and PR):

1. Create a fresh Python 3.12 virtual environment and install without the
   pins: `python -m pip install -e ".[dev]"`.
2. Regenerate the pins, keeping the header comment:
   `python -m pip freeze --exclude-editable`, pasted below the header of
   `constraints.txt`.
3. Run `python -m pytest -q`, `ruff check .`, `python scripts/validate_docs.py`
   and `python scripts/local_check.py`.
4. Open a PR that names the packages whose versions changed, and let CI pass
   on it before merging.

Raise a range in `pyproject.toml` (for example `mcp>=2,<3`) only in a
reviewed PR, together with the new pins.

## Live smoke workflow

`live.yml` runs `scripts/live_smoke.py` every Monday at 10:18 UTC and can also
be started by hand (Actions, "Weekly public YouTube API smoke", "Run
workflow"). It is read-only: one search and one `videos.list` call with no
OAuth and no writes.

It needs the repository secret `YOUTUBE_LIVE_SMOKE_API_KEY`. Without it the run
fails with "The scheduled YouTube API key is missing", as it did on 2026-11-30.
The repository owner sets it up once:

1. In the team's Google Cloud project, create an API key and restrict it to
   "YouTube Data API v3" only. Do not create an extra project for quota.
2. In GitHub, open Settings, "Secrets and variables", Actions, "New repository
   secret". Name it `YOUTUBE_LIVE_SMOKE_API_KEY` and paste the key there. Never
   paste the key into chat, an issue, a commit or an AI tool.
3. Start the workflow by hand and record the result here.

| Date | Trigger | Result |
| --- | --- | --- |
| 2026-11-30 | schedule | FAIL: secret missing |
| 2026-12-03 | manual (`workflow_dispatch`) on `e4a3da5` | PASS: secret added; live search and public metadata retrieval |

## Stage 4 readiness (#78)

Checks to finish before the Stage 4 demo (SK-04, NFR-03). Record each run
here with its date; log any failure as a `defect` issue and in the defect log.

### `local-check` on more than one machine

| Date | Machine | OS, Python | Result | By |
| --- | --- | --- | --- | --- |
| 2026-12-03 | Development machine 1 | Windows 11, Python 3.12.7 | PASS: 5/5 steps (643 tests) | AI-assisted run for #71 |
| - | Second team member's machine | to record | **Open**: needs a second person and machine | - |

Steps on the second machine: clone, create a Python 3.12 virtual
environment, `python -m pip install -c constraints.txt -e ".[dev]"`, then run
the `local-check` skill (`python scripts/local_check.py`) and copy the five
report lines here.

### Re-authorisation after the 7-day Testing-mode expiry

Testing-mode refresh tokens last seven days, and `invalid_grant` must clear
the credential and ask for re-authorisation
([[brain/resources/youtube-api/oauth-testing-expiry]]). Unit tests cover the
logic (`tests/unit/test_oauth.py::test_invalid_grant_erases_token_until_explicit_reauthorisation`,
`tests/unit/test_oauth_flow.py::test_refresh_failure_deletes_token_with_reauth_instructions`);
this manual check covers the real Google behaviour.

1. Day 0: `python -m youtube_mcp.server --authorise`; call `auth_status` in
   the demo client and note the date.
2. Day 8 or later, without re-authorising: call `recommend_videos {}`. Expect
   `auth_required` whose `next_action` names `--authorise`, and `auth_status`
   reporting no stored grant.
3. Run `--authorise` again, call `recommend_videos {}` and expect `ok`.
4. Re-authorise again the day before the demo
   ([ADR-0014](../adr/0014-demo-client.md)).

| Authorised on | Checked on | Step 2 result | Step 3 result | By |
| --- | --- | --- | --- | --- |
| - | - | **Open**: needs a real Google account and a 7-day wait | - | - |

### Weekly live smoke

Add each Monday's `live.yml` run (and any manual run) to the table in
[Live smoke workflow](#live-smoke-workflow) until the demo. Runs on record:
2026-11-30 FAIL (secret missing), 2026-12-03 PASS (manual). The next
scheduled runs are on Mondays at 10:18 UTC.

## Test layers

| Layer | Folder | Count (2026-12-02) | Covers |
| --- | --- | --- | --- |
| Unit (TQ-01) | `tests/unit/` | 416 tests | similarity scoring, duration parsing, playlist selection and constraints, validation, quota, cache, OAuth flow, errors, envelopes, Brain scripts, `local-check` |
| Integration (TQ-02) | `tests/integration/` | 121 tests | each service with `FixtureProvider`; `LiveProvider` with `httpx.MockTransport` (library limits, writes, grants); `local-check` against the real fixture server |
| End-to-end (TQ-03) | `tests/e2e/` | 26 tests | an MCP client against the stdio server: FR-01 to FR-05, elicitation accept, decline and unsupported, replay, cancel, invalid input, auth required |

Negative tests (TQ-04) and quota rejection (TQ-06) are mapped test by test in
[traceability.md](../traceability.md#testing-requirements). Fixtures in
`tests/fixtures/` are synthetic and include prompt-injection titles.

## Negative and security test review (TQ-04, #77)

Reviewed 2026-12-03 against TQ-04 and the security-testing list. "Covered"
names the existing tests; "Added" names the tests written in #77.

| Area | Before the review | Gap | Added |
| --- | --- | --- | --- |
| OAuth scopes | read-only first, no escalation, unexpected scope rejected (`test_oauth_flow.py`) | nothing proved that no other scope is requested anywhere | `tests/unit/test_security_gaps.py::test_only_the_two_minimum_youtube_scopes_exist` |
| Token storage | refresh token only in the OS store, user-only file store, never logged (`test_oauth_flow.py`, `test_oauth.py`) | none | - |
| Secrets | gitleaks history scan in CI; `.gitignore` test | no offline check of the working tree | `test_no_secrets_in_repository_text` (Google key, access/refresh token, client secret, private key patterns) |
| Input validation | `test_validation.py`; invalid input over MCP gives `invalid_input` with no provider calls | **defect D-05**: the MCP SDK coerced `"5"`, `true`, `2.0` to integers and `"yes"`, `"on"`, `1` to `true` before validation, so `allow_unknown_language="yes"` opted in | strict argument types in `mcp/tools.py`; `tests/e2e/test_strict_arguments.py` (11 rejected cases, schema types) |
| Prompt injection | injection titles never write (`test_playlist_creation.py`, `test_workflows.py`, `test_video_to_playlist.py`) | no test that a title with newlines or Unicode line separators cannot add lines (a fake video, a fake "confirmed") to the confirmation question | `test_titles_cannot_add_lines_to_the_confirmation_question` (4 cases), `test_long_titles_are_truncated_in_the_question` |
| Personal data | synthetic fixtures; envelopes carry only safe fields (`test_errors.py`, `test_schemas.py`) | no test that the proposal owner is a one-way fingerprint, or that fixtures hold no email addresses | `test_account_fingerprint_is_a_hash_not_the_channel_id`, `test_fixtures_contain_no_email_addresses_or_real_accounts` |
| Rate limiting | retry once then `rate_limited` (`test_live_mapping.py`, `test_provider.py`); quota exhaustion stops writes | rate limiting in the middle of playlist creation was untested | `test_playlist_creation.py::test_rate_limit_mid_creation_stops_adding_and_reports_rest_as_failed` |
| Quota (TQ-06) | over budget makes no calls for every service | seeded proposals (new in #64) | added in #66 and #70 |

## Skill evaluations (TQ-07)

Each row is one evaluation run. Re-run every skill before each stage
submission and add new rows; never edit old rows.

| Date | Stage | Skill | Evaluation | Evidence | Result |
| --- | --- | --- | --- | --- | --- |
| 2026-11-29 | 1 | SK-01 `brain-ingest` | Three research notes produced; sources and requirement IDs checked by a human | `docs/stage-reviews/stage-1-review.md`; notes pass `validate_docs.py` | PASS (one silent fetch failure caught in review) |
| 2026-11-29 | 1 | SK-04 `local-check` (3-step version) | Ran on Windows, Python 3.12.7 | `docs/stage-reviews/stage-1-review.md` | PASS after audit fixes |
| 2026-12-02 | 2 | SK-02 `brain-refine` | Seeded vault with a duplicate (same title in `inbox/` and `resources/`), a broken link, an unfiled note and missing metadata | Before: `brain_audit.py` 2 errors, 7 warnings. The skill merged the duplicate (union of facts, sources, requirements, earliest date), repaired the link, filed the note in `areas/engineering/`, added metadata, updated the index and logged the run. After: 0 errors, 0 warnings. Output kept in `tests/fixtures/brain_refine_eval/refined/`; `tests/unit/test_brain_audit.py` checks both vaults in CI | PASS |
| 2026-12-02 | 2 | SK-02 `brain-refine` | Real vault refine run | Moved `stage-1.md` to `archive/`, added the Stage 2 project note, the AI-session note and the engineering area note, updated the index and logged the run. `brain_audit.py`: 0 errors, 0 warnings | PASS |
| 2026-12-02 | 2 | SK-03 `brain-query` | Q1, answerable: "How long do OAuth refresh tokens last in Testing mode and what must the server do?" | Answer: seven days, earlier on revocation; on `invalid_grant`, clear the credential and report re-authorisation; refresh tokens go in the OS store. Every claim cited [[brain/resources/youtube-api/oauth-testing-expiry]]; the search ranked it first | PASS |
| 2026-12-02 | 2 | SK-03 `brain-query` | Q2, not answerable: "Which MCP client will be used for the Stage 4 live demo?" | `brain_search.py` returned keyword matches (`stage-1`, `mcp-tools-and-elicitation`, `index`). Reading them showed no answer (OD-02 is open), so the skill replied "not in the vault" and suggested an ADR. The search alone could not decide this; the skill's read-before-answering step did | PASS |
| 2026-12-02 | 2 | SK-03 `brain-query` | Draft an ADR from the vault | Drafted [ADR-0005](../adr/0005-similarity-scoring.md), which cites three distilled notes and passes `validate_docs.py`; status left Proposed for the team (accepted in PR #61) | PASS |
| 2026-12-02 | 2 | SK-04 `local-check` (5-step version) | Clean run on Windows 11, Python 3.12.7 | `PASS 1. Build`, `PASS 2. Automated tests`, `PASS 3. Start local server (protocol 2026-07-28, 10 tools listed)`, `PASS 4. Invoke read-only tool`, `PASS 5. Report 4/4` | PASS |
| 2026-12-02 | 2 | SK-04 `local-check` | Deliberately broken step: `--skip-tests --fixtures tests/fixtures/does-not-exist.json` | Step 3 FAIL with the server's `FileNotFoundError`, step 4 SKIP, step 2 SKIP, overall FAIL, exit code 1. `tests/unit/test_local_check.py` and `tests/integration/test_local_check_server.py` cover it in CI | PASS |
| 2026-12-03 | 3 | SK-01 `brain-ingest` | Ingest the official Pydantic Strict Mode and Conversion Table pages (behind defect D-05) | Added [[brain/resources/mcp/tool-argument-types]] with source URLs and access date, source-grounded findings kept apart from interpretation, NFR-04 and TQ-04, issue #77, two wikilinks; index and log updated; `validate_docs.py` and `brain_audit.py` clean | PASS |
| 2026-12-03 | 3 | SK-02 `brain-refine` | Re-run of the seeded-vault evaluation and an audit of the real vault | Seeded vault: 2 errors, 7 warnings; refined vault: 0 and 0 (same as Stage 2). Real vault: 0 errors, 0 warnings | PASS |
| 2026-12-03 | 3 | SK-03 `brain-query` | Q1, answerable: "How many `search.list` calls are available per day, and what does one search page cost?" | Answer: a separate 100-call daily search bucket, and every page counts as one request, cited to [[brain/resources/youtube-api/quota-buckets]]. **Finding:** `brain_search.py` ranked that note 8th because it never says `search.list`; the skill's index walk (step 2) found it. The method name was added to the note in #72; its score rose but it still ranks 8th, so `brain_search.py` ranking needs a follow-up issue | PASS (with finding) |
| 2026-12-03 | 3 | SK-03 `brain-query` | Q2, not answerable: "Which desktop AI clients support MCP form elicitation?" | Top hit [[brain/resources/mcp/mcp-tools-and-elicitation]] lists this as an open question, so the reply was "not in the vault", with `brain-ingest` suggested (matches the ADR-0014 TODO) | PASS |
| 2026-12-03 | 3 | SK-04 `local-check` | Clean run on Windows 11, Python 3.12.7 | `PASS 1. Build`, `PASS 2. Automated tests (643 passed, 1 skipped)`, `PASS 3. Start local server (protocol 2026-07-28, 10 tools listed)`, `PASS 4. Invoke read-only tool`, `PASS 5. Report 4/4`; exit 0 | PASS |
| 2026-12-03 | 3 | SK-04 `local-check` | Deliberately broken: `--skip-tests --fixtures tests/fixtures/does-not-exist.json` | Step 3 FAIL (`MCPError: Connection closed`, with the server's stderr above the report), step 4 SKIP, step 2 SKIP, `FAIL 5. Report 1/4`, exit 1 | PASS |
| 2026-12-03 | 3 | SK-05 `video-to-playlist` | Accept: the skill's steps followed over the real stdio fixture server with the `demo_client.py` session runner | Quota status, then `get_video_details(Fixture0001)`, `find_similar_videos(n=49)`, `propose_playlist` with 11 seeds (3 videos, 12:00, 3 of 3 checks, unusable seeds in `skipped_seeds`), then `create_playlist_from_proposal`: the question named all three videos, the proposal ID and digest, showed the `Fixture0007` injection title as data, and the playlist was created as **private** only after `yes`. The analysis read "3 videos, 12:00 total (3:00 to 5:00 each, median 4:00); 2 channels; languages: en 3; 3 of 3 checks passed." **Notes:** fixture mode records no quota use, so before and after are equal; the question's "Estimated quota: 200 units" counts only the inserts, while `tools.md` gives 203 including 3 `channels.list` reads | PASS |
| 2026-12-03 | 3 | SK-05 `video-to-playlist` | Decline (`no`) and a client without elicitation | Both returned `confirmation_failed` with the manual export in `next_action`; no playlist was created | PASS |
| 2026-12-03 | 3 | SK-05 `video-to-playlist` | Automated cases: accept, decline x3, no elicitation, injection x2, over budget (search and write) | `tests/e2e/test_video_to_playlist.py`: 9 passed | PASS |

## Defect log (TQ-08)

| ID | Found | Defect | Fix | Regression test |
| --- | --- | --- | --- | --- |
| D-01 | 2026-11-29 | CI failed on every run since PR #26: unpinned ruff rules | Pinned `[tool.ruff.lint] select` | CI lint step |
| D-02 | 2026-11-29 | MCP tools returned no structured content with `mcp` 2.3.0 (`-> dict`) | Return `dict[str, Any]` | `scripts/smoke_mcp.py` in CI; `tests/e2e/test_server.py` |
| D-03 | 2026-12-02 | `LiveProvider.get_library()` read without limits and never set `Library.truncated`, despite ADR-0003 and the plan; the field did not exist, and services read it with `getattr` | Added the field and the four limit constants, capped paging, and a 58-unit pre-check | `tests/integration/test_live_library.py::test_large_library_stops_at_read_limits_and_sets_truncated`, `::test_library_pre_check_rejects_before_any_request` |
| D-04 | 2026-12-02 | `local-check` reported 3 steps instead of the 5 that SK-04 requires, and had no FAIL-path test | Rewrote `scripts/local_check.py` with five reported steps | `tests/unit/test_local_check.py` |
| D-05 | 2026-12-03 | MCP tool arguments were coerced by the SDK before validation: `n="5"`, `n=true` and `total_duration_s=600.0` were accepted, and `allow_unknown_language="yes"` (or `"on"`, `1`) opted in to unknown-language videos, bypassing `validation.playlist_constraints` (found in the #77 review; GitHub `defect` issue still to open) | `StrictInt` and `StrictBool` argument types in `mcp/tools.py` | `tests/e2e/test_strict_arguments.py` |

Open a GitHub issue labelled `defect` for each new defect and link its
regression test here.
