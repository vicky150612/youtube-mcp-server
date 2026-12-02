# Changelog

All notable changes, grouped by stage. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions are Git
tags on `main` at the end of each stage.

## [Unreleased] - Stage 2 (Design), planned tag `v0.2.0`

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

## [0.1.0] - Stage 1 (Requirements), tag not yet created

### Added
- SRS v1.0 (kept out of Git by team decision), `AGENTS.md`, the PARA Brain
  vault with index and log, and 12 `brain-ingest` research notes.
- Repository skeleton, fixture CI (`ci.yml`) and the weekly live smoke
  workflow (`live.yml`).
- Provider, OAuth, quota and cache infrastructure (PR #26); the FR-01 to
  FR-05 services and all ten MCP tools (PRs #31-#48).
