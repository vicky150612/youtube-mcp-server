# Stage 2 review

**Date:** 2026-12-02
**Scope:** Stage 2 (Design) deliverables from `SDLC_and_Workflow.pdf` section 7
and the team's Stage 2 brief: design documentation and UML diagrams, ADRs
citing Brain notes, the `brain-refine` and `brain-query` skills, the first
working `local-check`, and an updated Brain with this review note (SB-02).
**Prepared by:** ChadDadChag, with an AI-assisted audit and implementation
([[brain/projects/youtube-mcp/stage-2-ai-session]]). A human must review every
change before merge.

## Deliverables

| Deliverable | Result |
| --- | --- |
| Design doc with UML diagrams (SE-02) | `docs/architecture/System_Design.md`: 14 Mermaid diagrams covering context, layers, deployment, provider/service classes, the domain model, ER, five sequence diagrams (FR-01, FR-03/04, FR-05 propose and create, OAuth), quota activity, proposal state and skills. All render with Mermaid 11.4.1. The Interface Plan is synced with the code |
| ADRs (SE-03, SB-03) | Renumbered `0001`-`0011` with an index and a template. 0001-0003 were already accepted; 0004-0011 were new and were accepted on 2026-12-02 in PR #61. Every ADR cites at least one distilled note; `validate_docs.py` passes |
| `brain-refine` (SK-02) | `skills/brain-refine/SKILL.md` and `scripts/brain_audit.py`. The seeded-vault evaluation and the real vault run both pass |
| `brain-query` (SK-03) | `skills/brain-query/SKILL.md` and `scripts/brain_search.py`. Evaluations pass: an answerable question, an unanswerable question, and an ADR draft |
| `local-check` (SK-04) | Five separately reported steps; a deliberately broken step is reported FAIL. It has unit and integration tests |
| Brain (SB-01, SB-02) | Refine run logged. `stage-1` archived. New notes: Stage 2 project, Stage 2 AI session, and the first `areas/engineering` note. Index restructured |
| Also required by the SDLC brief | `docs/development-plan.md` (SE-04), `docs/traceability.md` (SE-05), `docs/api/tools.md` (SE-07), `docs/testing/README.md` (TQ-07, TQ-08), `CHANGELOG.md` |

## What worked

- **Implementation is ahead of the plan.** All five FRs and ten MCP tools were
  merged with unit, integration and e2e tests. That let the design document
  describe real code instead of intentions, and every diagram was checked
  against the source.
- **The provider boundary paid off.** The library-limit fix (D-03) touched
  only `providers/live.py` and the model; services and tools needed no change.
- **The new Brain tooling is deterministic.** `brain_audit.py` and
  `brain_search.py` made the Brain skills testable, so their evaluations now
  run in CI.

## What did not work

1. **Reviews were skipped.** PRs #31 to #48 were each merged by their own
   author with no recorded GitHub review. This breaks `AGENTS.md`, SB-05 and
   AIP-01.
2. **An "accepted" design was never implemented.** ADR-0003 and the plan said
   `get_library()` was capped and set `Library.truncated`. Neither existed, and
   services hid the gap with `getattr(..., False)` (D-03).
3. **Docs drifted from code.** The plan still marked six existing modules as
   "planned" and named a file that did not exist (`recommendations.py`).
4. **Open decisions stayed implicit.** OD-01 and OD-05 to OD-09 were decided in
   code without ADRs. OD-02 (demo client) and OD-04 (summary source) are still
   open and block Stage 3 and 4.
5. **The live workflow has never passed.** The weekly `live.yml` run on
   2026-11-30 failed with "The scheduled YouTube API key is missing": the
   `YOUTUBE_LIVE_SMOKE_API_KEY` repository secret is not set. The PR #45 merge
   also failed CI's `git diff-tree --check` step, because files stored with
   CRLF line endings fail that whitespace check.
6. **The requirements source is fragile.** The approved SRS v1.0 is not in Git,
   and only a v0.2.0 copy was found on the reviewing machine.

## What to change

- **Reviews:** a reviewer other than the author approves every PR before
  merge. Consider branch protection on `main`
  ([[brain/areas/engineering/review-and-branching]]).
- **Issues:** open an issue for each Stage 2 deliverable now, and split
  `stage-2-design` into small PRs (skills, local-check, library limits, design
  doc, ADRs, docs, Brain) so each one is reviewable.
- **Same-PR updates:** when behaviour changes, update the plan,
  `traceability.md` and `docs/api/tools.md` in the same PR. Reviewers check
  this.
- **ADRs before code:** record each OD decision as an ADR before or with the
  code that implements it. Accept or amend ADRs 0004-0011, decide ADR-0009,
  and write ADRs for OD-02 and OD-04 at the start of Stage 3.
- **Shared SRS:** keep the approved SRS v1.0 in a team-shared location and
  record its checksum in the Brain, so every member checks against the same
  version.
- **Releases:** tag `v0.1.0` and `v0.2.0` after merge.
- **CI health:** the repository owner adds the `YOUTUBE_LIVE_SMOKE_API_KEY`
  secret (a key restricted to the YouTube Data API). Normalise line endings
  with a `.gitattributes` (`* text=auto eol=lf`) in its own PR so the
  whitespace check stops failing on CRLF files.

## Verification (2026-12-02, Windows 11, Python 3.12.7, fresh `.venv`)

| Check | Result |
| --- | --- |
| `python -m pip install -e ".[dev]"` | PASS |
| `ruff check .` | PASS |
| `python -m pytest -q` | PASS: 563 passed, 1 skipped (416 unit, 121 integration, 26 e2e) |
| `python scripts/validate_docs.py` | PASS |
| `python scripts/brain_audit.py` | PASS, 0 errors, 0 warnings |
| `python scripts/local_check.py` | PASS, all five steps |
| Mermaid render of all 14 diagrams | PASS (Mermaid 11.4.1 in a browser) |
| Hosted CI and gitleaks | PASS on PR #49 and on `main` after the PR #49 and PR #61 merges |

## Follow-up status (2026-12-03)

| Item | Status |
| --- | --- |
| Review of the Stage 2 PR | Done: PR #49 approved by a second member and merged |
| Accept ADRs 0004-0011, decide ADR-0009 | Done in PR #61; ADR-0009 is tools-only |
| Tags `v0.1.0` and `v0.2.0` | Done |
| Stage 2 issues | Opened and then deleted by repository-owner decision; traceability links PR #49 directly. Stage 3 work uses issues again |
| `.gitattributes` and line-ending normalisation | Done in the Stage 2 follow-up PR |
| `YOUTUBE_LIVE_SMOKE_API_KEY` secret and a passing `live.yml` run | Done: secret added; manual run on 2026-12-03 passed (see [docs/testing/README.md](../testing/README.md#live-smoke-workflow)) |

## Dated skill evaluations (TQ-07)

Recorded in [docs/testing/README.md](../testing/README.md#skill-evaluations-tq-07)
for SK-02, SK-03 and SK-04 on 2026-12-02.
