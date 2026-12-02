# Development Plan and Task Breakdown

**Requirement:** SE-04. **Status:** Stage 2 draft for team review,
2026-12-02. The SRS (`YT-MCP-SRS.pdf` v1.0) is the requirements authority;
stage deliverables come from `SDLC_and_Workflow.pdf` section 7.

## Team and ownership

| Member | GitHub | Main areas |
| --- | --- | --- |
| Jithamanyu | `Jithamanyu404` | Provider, OAuth, quota, cache, fixtures, CI (#3-#6, #16-#19) |
| Shashank Peddi | `vicky150612` | MCP server and tools, validation, engagement analysis, playlist proposal and confirmation (#7, #8, #12-#15) |
| Saketh Kumar Reddy Chagari | `ChadDadChag` | Similarity, recommendations, research notes, Stage reviews (#9-#11) |

Every member authors Brain notes and reviews another member's PRs (SB-06,
AIP-01).

## Branching, review and release

The full practice is in [[brain/areas/engineering/review-and-branching]].
In summary:

- **Branches:** `Issue-<n>` for code, `docs/<topic>` for documents, Brain
  notes and skills, `stage-<n>-<topic>` for a stage bundle. Never commit to
  `main`.
- **Reviews:** every PR needs at least one approving review from another
  member before merge. Authors do not merge their own unreviewed PRs.
- **CI:** `ci.yml` must be green (build, ruff, tests, MCP smoke, docs and
  skill validation, gitleaks).
- **Releases:** tag `main` at the end of each stage (`v0.1.0`, `v0.2.0`,
  `v0.3.0`, `v1.0.0`) and add a [CHANGELOG](../CHANGELOG.md) entry.

## Stage plan

| Stage | Deliverables (SDLC 7) | Status |
| --- | --- | --- |
| 1 Requirements | SRS, PARA vault with index and log, at least 10 `brain-ingest` notes, AGENTS.md, repo and CI skeleton | Done (see `docs/stage-reviews/stage-1-review.md`); tag `v0.1.0` created |
| 2 Design | Architecture and design docs, diagrams, `brain-refine`, `brain-query`, first `local-check` | Done (merged in PR #49; ADRs 0004-0011 accepted 2026-12-02) |
| 3 Testing and CI | CI plan and results, `video-to-playlist` with test results, defect log with regression tests, review note | Planned |
| 4 Review | Live demo of FRs in a client, product skill end to end, `local-check` and `brain-query` live, a requirement walked from note to ADR, code and test, final tag | Planned |

## Stage 2 task breakdown

Stage 2 was merged in PR #49. Per repository-owner direction, individual
Stage 2 issues were deleted; link the merged PR directly from
[traceability.md](traceability.md).

| Task | Output | Requirement | Suggested owner |
| --- | --- | --- | --- |
| System design document with UML, ER, sequence, state and activity diagrams | `docs/architecture/System_Design.md` | SE-02 | Saketh |
| Sync the interface plan with the code | `docs/architecture/Architecture_and_Interface_Plan.md` | SE-02 | Shashank |
| Library read limits and `Library.truncated` | `providers/live.py`, `models/library.py`, tests | NFR-02.2, FR-04 | Jithamanyu |
| Renumber and complete ADRs 0001-0011 | `docs/adr/` | SE-03, SB-03 | All (one reviewer per ADR) |
| `brain-refine` skill, audit script and seeded evaluation | `skills/brain-refine/`, `scripts/brain_audit.py` | SK-02 | Saketh |
| `brain-query` skill and search helper | `skills/brain-query/`, `scripts/brain_search.py` | SK-03 | Shashank |
| `local-check` five-step report and FAIL test | `skills/local-check/`, `scripts/local_check.py` | SK-04 | Jithamanyu |
| Development plan, traceability, tool API reference, testing docs, changelog | `docs/` | SE-04, SE-05, SE-07, TQ-07 | All |
| Brain refine run, Stage 2 note, AI-session note, Stage 2 review | `brain/`, `docs/stage-reviews/stage-2-review.md` | SB-01, SB-02, AIP-03 | All |
| Decide ADR-0009 (MCP resources) | Accepted ADR-0009: tools-only | NFR-09 | All |
| Tag `v0.1.0` (Stage 1) and `v0.2.0` (Stage 2) after merge | Git tags v0.1.0 and v0.2.0 | Release rule | Repository owner |

## Stage 3 task breakdown (planned)

| Task | Requirement |
| --- | --- |
| Decide OD-04 (summary source: metadata or user-supplied transcript) and OD-02 (demo client) as ADRs | SK-05, NFR-09 |
| `video-to-playlist` skill: summarise, FR-01, propose, confirm, FR-05, analysis, with fixture e2e test | SK-05 |
| CI plan and results document; coverage report | TQ-05, Stage 3 |
| Defect log with a regression test per significant defect | TQ-08 |
| Negative-test gap review against TQ-04 and the security testing table | TQ-04 |
| Dependency lock or constraints file | NFR-08 |
| Stage 3 review note and skill evaluations | SB-02, TQ-07 |

## Stage 4 task breakdown (planned)

Live demo script for FR-01 to FR-05 in the chosen client, `video-to-playlist`
end to end, `local-check` and `brain-query` live, a walk-through from
requirement to Brain note, ADR, code and test, and the `v1.0.0` tag.

## Risks

| Risk | Mitigation |
| --- | --- |
| Search bucket (100/day) exhausted during demo preparation | ADR-0011 caps; rehearse on fixtures; live smoke budget in `live.yml` |
| Testing-mode tokens expire after 7 days before the demo | Re-run `--authorise` the day before; ADR-0002 |
| Unreviewed merges (PRs #31-#48 had no recorded review) | Review rule above; consider branch protection |
| New `mcp` release breaks CI | Pin or constrain dependencies in Stage 3 |
