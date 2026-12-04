# Changelog

All notable changes, grouped by stage. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions are Git
tags on `main` at the end of each stage.

## [0.3.0] - Stage 3 (Testing and CI)

Release procedure: create tag `v0.3.0` from `main` after this approved
submission merges.

### Added
- `propose_playlist` takes optional `seed_video_ids` (1 to 50 video IDs or
  URLs). Candidates then come from one `videos.list` call in the given order,
  with no search (2 G); unusable seeds are listed in `skipped_seeds`
  (ADR-0012, #64).
- A deterministic playlist `analysis` (durations, channels, languages,
  checks, one-line summary) in the `propose_playlist` and
  `create_playlist_from_proposal` results (#65).
- `video-to-playlist` skill (SK-05) and its five-step MCP end-to-end test
  (#69, #70); ADR-0013 decides the summary source (metadata only, OD-04).
- `scripts/demo_client.py`, a terminal MCP client with elicitation for the
  Stage 4 demo, with tests; ADR-0014 decides the demo client (OD-02) (#73).
- `constraints.txt` pins the versions installed by `ci.yml` and `live.yml`
  (#76).
- Coverage in CI with `pytest-cov` (line + branch, approved 85% threshold;
  90.0% measured), uploaded as the `coverage-report` artifact (#75).
- `docs/testing/ci-plan.md`: the CI plan with gates, the live budget and
  results of real runs (#74).
- Negative and security tests from the TQ-04 gap review (#77), the seeded-path
  tests (#66) and the Stage 4 readiness checklist (#78).
- Brain: Stage 3 project and AI-session notes, and a resource note on strict
  argument types. Stage 3 skill evaluations (#71) and the Stage 3 review note
  (#79).

### Fixed
- D-05: MCP tool arguments were coerced by the SDK before validation (for
  example `allow_unknown_language="yes"` opted in). Scalar arguments are now
  `StrictInt` and `StrictBool`.
- D-06: the playlist confirmation question now shows the full creation cost
  (writes plus account checks), matching `docs/api/tools.md` (#99).
- D-07: Brain search now ranks concise, exact notes above longer partial
  matches, with deterministic path tie-breaking (#100, PR #102).

### Changed
- `brain/projects/youtube-mcp/stage-2.md` moved to `brain/archive/`.
- `docs/testing.md` (plan, test cases TC-01 to TC-43, results, skill
  evaluations) and `docs/defects.md` (defect log with `defect` issues #98 to
  #100) added; the Stage 3 review note moved to the Brain.
- The README, `docs/api/tools.md`, the Interface Plan, the system design and
  `docs/traceability.md` describe the new parameters, models and skill.

## [0.2.0] - Stage 2 (Design)

### Added
- `docs/architecture/System_Design.md`: system design with context, layer,
  deployment, class, domain, ER, sequence, activity and state diagrams (SE-02).
- ADRs 0004-0011 and `docs/adr/README.md`. ADRs 0001-0003 were renumbered and
  completed with context, options and consequences (SE-03).
- `brain-refine` skill (SK-02) with `scripts/brain_audit.py` and a seeded
  evaluation vault.
- `brain-query` skill (SK-03) with `scripts/brain_search.py` and an ADR
  template.
- `docs/development-plan.md` (SE-04), `docs/traceability.md` (SE-05),
  `docs/api/tools.md` (SE-07), `docs/testing/README.md` (TQ-07, TQ-08).
- Brain: Stage 2 project note, Stage 2 AI-session note, and an engineering
  area note on branching, review and releases.
- `docs/stage-reviews/stage-2-review.md` (SB-02).

### Changed
- `local-check` (SK-04) now reports five steps separately, has a
  deliberately-broken mode, and is tested.
- `LiveProvider.get_library()` enforces the agreed library read limits (200
  likes, 200 subscriptions, 20 playlists x 50 items), pre-checks
  `LIBRARY_READ_COST`, and sets the new `Library.truncated` field (defect D-03).
- The Interface Plan now matches the Stage 2 code.
- `brain/projects/youtube-mcp/stage-1.md` moved to `brain/archive/`.

## [0.1.0] - Stage 1 (Requirements)

### Added
- SRS v1.0 (kept out of Git by team decision), `AGENTS.md`, the PARA Brain
  vault with index and log, and 12 `brain-ingest` research notes.
- Repository skeleton, fixture CI (`ci.yml`) and the weekly live smoke
  workflow (`live.yml`).
- Provider, OAuth, quota and cache infrastructure (PR #26); the FR-01 to
  FR-05 services and all ten MCP tools (PRs #31-#48).
