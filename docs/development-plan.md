# Development Plan and Task Breakdown

**Requirement:** SE-04. **Status:** Stage 3 accepted by Shashank Peddi
(`vicky150612`) on 2026-12-04; create its release tag after this submission is
merged. The SRS (`YT-MCP-SRS.pdf` v1.0) is the requirements authority; stage
deliverables come from `SDLC_and_Workflow.pdf` section 7.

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
| 3 Testing and CI | CI plan and results, `video-to-playlist` with test results, defect log with regression tests, review note | Accepted 2026-12-04; tag `v0.3.0` after merge |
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

## Stage 3 task breakdown

**Stage goal (SDLC section 7):** a continuous testing and CI plan with
results, the `video-to-playlist` skill (SK-05) with test results, a defect
log with regression tests, and the Stage 3 review note. Tag `v0.3.0` at the
end. The breakdown was established on 2026-12-03. Each row has a GitHub issue (#63 to #79);
link it from the PR (`Closes #n`) and in [traceability.md](traceability.md).

### Stage 3 implementation status

- Seeded proposals connect FR-01 similar-video results to SK-05 playlist
  proposals; playlist analysis is returned by proposal and creation tools.
- ADR-0013 selects `get_video_details` metadata as the SK-05 summary source.
- ADR-0014 selects `scripts/demo_client.py` as the primary elicitation-capable
  demo client. All three Stage 3 ADRs and the 85% coverage threshold were
  approved by Shashank Peddi (`vicky150612`) on 2026-12-04.
- The Stage 3 implementation and CI gates pass. Stage 4 still requires the
  separately recorded live demo, second-machine check, and seven-day OAuth
  re-authorisation evidence before the final `v1.0.0` release.

### Shashank Peddi (`vicky150612`): server support for SK-05

| Issue and task | Output | Requirement |
| --- | --- | --- |
| #63 ADR-0012: build a proposal from seed videos | `docs/adr/0012-*.md` citing a distilled note | SE-03, SK-05 |
| #64 Optional `seed_video_ids` (at most 50, validated) on `propose_playlist`: candidates come from one `videos.list` call instead of a search; same constraints, quota pre-check, proposal binding and confirmation | `services/playlist.py`, `services/validation.py`, `mcp/tools.py` | FR-05, SK-05, NFR-02, NFR-04 |
| #65 Playlist analysis for SK-05 step 5 (total and spread of durations, channels, languages, checks) in the proposal and create results | same files, `docs/api/tools.md` | SK-05, FR-05 |
| #66 Unit and integration tests: over budget makes no calls, private or deleted seeds skipped, impossible constraints, seeds with injection titles still need confirmation | `tests/unit/`, `tests/integration/` | TQ-01, TQ-02, TQ-04, TQ-06 |
| #67 Release: tag `v0.3.0` and add the CHANGELOG section after the Stage 3 merge | Git tag, `CHANGELOG.md` | Release rule |

### Saketh Kumar Reddy Chagari (`ChadDadChag`): the skill and the Brain

| Issue and task | Output | Requirement |
| --- | --- | --- |
| #68 ADR-0013: OD-04, metadata-only summary source (no transcripts or scraping) | `docs/adr/0013-*.md` | SE-03, SK-05, NFR-01 |
| #69 `video-to-playlist` skill: summarise from `get_video_details`, `find_similar_videos`, `propose_playlist` with seeds, confirm, `create_playlist_from_proposal`, analysis. It cites Brain notes and never skips confirmation | `skills/video-to-playlist/SKILL.md` | SK-05, SB-03 |
| #70 End-to-end test of all five steps through an MCP client on fixtures: accept, decline, no elicitation, injection title, over budget | `tests/e2e/` | SK-05, TQ-03, NFR-04 |
| #71 Skill evaluations: SK-05 and a re-run of SK-01 to SK-04, dated | `docs/testing/README.md` | TQ-07 |
| #72 Brain: Stage 3 project note, SK-05 AI-session note, archive the Stage 2 note, update the index; traceability rows for SK-05 | `brain/`, `docs/traceability.md` | SB-01, SB-02, AIP-03, SE-05 |

### Jithamanyu (`Jithamanyu404`): CI and testing

| Issue and task | Output | Requirement |
| --- | --- | --- |
| #73 ADR-0014: OD-02, the demo client (must support MCP elicitation) | `docs/adr/0014-*.md` | SE-03, NFR-09 |
| #74 CI plan and results: what runs where and when, gates, the live budget, and a results table from real runs | `docs/testing/ci-plan.md` | TQ-05, Stage 3 |
| #75 Coverage with `pytest-cov` in CI, with an agreed threshold and the report uploaded as an artifact | `pyproject.toml`, `.github/workflows/ci.yml` | TQ-01, NFR-08 |
| #76 Dependency constraints or lock file, used by CI and `live.yml` | `constraints.txt` (or equivalent), workflows | NFR-08 |
| #77 TQ-04 and security-testing gap review (scopes, token storage, secrets, input validation, personal data, rate limiting), with the missing negative tests added | `tests/`, `docs/traceability.md` | TQ-04, NFR-03, NFR-05 |
| #78 Stage 4 preparation: `local-check` on a second machine, re-authorisation check (7-day tokens), weekly live smoke results logged | `docs/testing/README.md` | SK-04, NFR-03 |

### Shared

- Every member logs any defect they find as a `defect` issue with a
  regression test (TQ-08), authors at least one Brain note (SB-06), and
  reviews another member's PRs.
- The Stage 3 review note (`brain/projects/youtube-mcp/stage-3-review.md`,
  #79) is written together at the end.

### Order

1. ADR-0012 and ADR-0013 first; agree the `seed_video_ids` interface in the
   ADR-0012 PR so the skill can be drafted against fixtures in parallel.
2. Seeded proposals and analysis, then the skill and its e2e test.
3. CI plan, coverage, constraints and the negative-test review run in
   parallel with steps 1 and 2.
4. Skill evaluations, Brain updates, the review note, then tag `v0.3.0`.

## Stage 4 task breakdown (planned)

Live demo script for FR-01 to FR-05 in the chosen client, `video-to-playlist`
end to end, `local-check` and `brain-query` live, a walk-through from
requirement to Brain note, ADR, code and test, and the `v1.0.0` tag.

## Risks

| Risk | Mitigation |
| --- | --- |
| Search bucket (100/day) exhausted during demo preparation | ADR-0011 caps; rehearse on fixtures; live smoke budget in `live.yml` |
| Testing-mode tokens expire after 7 days before the demo | Re-run `--authorise` the day before; ADR-0002 |
| Historical PRs merged without recorded review | Preserve the history accurately; require an independent human approval for future PRs and enable branch protection |
| New `mcp` release breaks CI | Pin or constrain dependencies in Stage 3 |
