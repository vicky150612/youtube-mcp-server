# Stage 1 review

**Date:** 2026-11-29
**Scope:** Stage 1 deliverables from `SDLC_and_Workflow.pdf` §7: SRS, PARA
Brain, at least 10 `brain-ingest` research notes, `AGENTS.md`, and the
repository and CI skeleton.
**Prepared by:** ChadDadChag, with an AI-assisted audit. A human must review it
before merge.

## Deliverables

| Deliverable | Result |
| --- | --- |
| SRS v1.0 (FR, NFR, SK) | Present locally. Gitignored by team decision. |
| PARA Brain with index and log | Present. Validated by `scripts/validate_docs.py`. |
| ≥ 10 `brain-ingest` research notes | 12 notes across three logged runs (see `brain/log.md`). |
| `AGENTS.md` | Present. Commands now match the README and CI. |
| Repository and CI skeleton | Present. CI was failing on `main`; fixed in this audit (see below). |

## Audit findings and fixes

1. **CI failed on every run since PR #26 (critical).**
   - The cause was `ruff check .`. `pyproject.toml` allowed `ruff>=0.12,<1`
     but selected no rules, and the installed ruff 0.17 enables more rules by
     default (import sorting, `__all__` sorting and others). Because lint
     failed first, the tests, MCP smoke, docs validation and secret scan never
     ran on `main`.
   - Fix: the rule set is now pinned with
     `[tool.ruff.lint] select = ["E4", "E7", "E9", "F"]`.
2. **The MCP smoke check failed once lint was fixed (critical).**
   - With `mcp` 2.3.0, tools annotated `-> dict` return no structured content,
     so `scripts/smoke_mcp.py` failed on `payload["ok"]`.
   - Fix: the three tools in `src/youtube_mcp/server.py` now return
     `dict[str, Any]`, which the SDK serialises as structured content. The
     smoke script in CI is the regression check for this.
3. **The architecture plan contradicted the merged code and ADRs (major).**
   - The plan said "Providers never check quota" and described `on_api_call`
     callbacks. The merged code and `docs/adr/0003-quota-and-cache.md` instead use a
     service pre-check plus a per-request reservation in `LiveProvider`.
   - The plan's quota models had two buckets; the code has three, matching SRS
     CON-02.
   - Fix: `docs/architecture/Architecture_and_Interface_Plan.md` §1–§2 now
     describe the actual contract, with a decision-log row. The plan also now:
     - marks planned Stage 2 modules
     - adds the `ForbiddenError` row
     - gives `n` (1..50) on all ranking tools
     - points the write grant at the Desktop OAuth ADR
4. **Build output was not ignored (minor).** `python -m build` and
   `local_check.py` left an untracked `dist/`. Fix: `build/` and `dist/` added
   to `.gitignore`.
5. **Setup documentation gaps (minor).**
   - The README did not say how to create the venv with Python 3.12
     specifically.
   - `AGENTS.md` omitted `validate_docs.py` and `scripts/`.
   - Fix: both files updated.
6. **Stale Brain status (minor).**
   - `brain/index.md` and `brain/projects/youtube-mcp/stage-1.md` still
     reported 4 or 9 notes and no CI.
   - Two research notes named a non-existent `LiveYouTubeProvider` class; the
     class is `LiveProvider`.
   - Fix: all corrected.

## Verification (2026-11-29, Windows, Python 3.12.7, fresh `.venv`)

| Check | Result |
| --- | --- |
| `python -m pip install -e ".[dev]"` | PASS (mcp 2.3.0, ruff 0.17.6) |
| `ruff check .` | FAIL before fix (15 errors, same as CI on `main`); PASS after |
| `python -m pytest -q` | PASS, 58 tests |
| `python scripts/validate_docs.py` | PASS |
| `python scripts/local_check.py` | Before fix: build PASS, tests PASS, smoke FAIL. After fix: all PASS |
| `git diff-tree --root -m --check HEAD`, `git diff --check` | PASS |
| Workflow YAML parse | PASS |
| gitleaks history scan | Not run locally: the Docker daemon was not running. A pattern search of all history for Google API keys, OAuth client secrets, access/refresh tokens and private keys found none. |
| Hosted CI | Not yet re-run; it runs when these changes are pushed in a PR. |

## Dated skill evaluation (TQ-7)

| Date | Skill | Evidence | Result |
| --- | --- | --- | --- |
| 2026-11-29 | SK-01 `brain-ingest` | Three notes produced on 2026-11-29 (`metadata-similarity-scoring`, `similarity-metadata-fields`, `content-based-recommendation`). All pass `validate_docs.py`. Sources and requirement IDs were checked by a human. One web fetch failed silently and was caught in review; see [[brain/projects/youtube-mcp/similarity-research-ai-session]]. | PASS with the noted fetch issue |
| 2026-11-29 | SK-04 `local-check` | `python scripts/local_check.py` on Python 3.12.7 | FAIL before the audit fixes (smoke step); PASS after |

## Open items for the team

Resolved by team decision on 2026-11-29:
- **Architecture agreement.** The plan is agreed by all three members, and the
  three ADRs are accepted.
- **Desktop OAuth design.** The team adopted incremental authorisation in two
  stages: read at sign-in, write only at playlist creation
  (`docs/adr/0002-desktop-oauth-grants.md`).
- **Library pre-check.** Fixed per-source read limits make the worst case
  `LIBRARY_READ_COST = 58` units ("Library read limits" in the plan).

Still open:
- **Library limits not yet in code (Stage 2).** `LiveProvider.get_library()`
  still pre-checks four units and pages without limits. It needs the limit
  constants, `LIBRARY_READ_COST`, the `Library.truncated` field (in
  `models/library.py` and the fixture provider) and tests. That work goes in
  its own reviewed PR.
- **Unpinned dependencies.** Dependency ranges are open (`mcp>=2,<3`,
  `ruff<1`). This audit pinned only ruff's rule set. A lock or constraints file
  is optional; consider it if CI breaks again on a new release.
- **Remaining skills.** `brain-refine`, `brain-query` (Stage 2) and
  `video-to-playlist` (Stage 3) do not exist yet. That is expected for Stage 1.
