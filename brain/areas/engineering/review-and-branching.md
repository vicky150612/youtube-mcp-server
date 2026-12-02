---
title: Branching, review and release practice
created: 2026-12-02
source:
  - "SDLC_and_Workflow.pdf section 4 (GitHub and Team Development) and section 6 (AI policy)"
  - "AGENTS.md, Branching, commits, and pull requests; Mandatory review"
  - "GitHub PR history of vicky150612/youtube-mcp-server, PRs #1-#48, checked 2026-12-02"
requirements: [SB-05, SB-06, AIP-01, AIP-02, SK-04, SE-04]
issues: []
---

# Summary

How the team branches, reviews, merges and releases. This is an ongoing
responsibility, so it lives in `areas/`. The full plan is in
`docs/development-plan.md`.

# Key findings

## Source-grounded findings

- The SDLC brief requires meaningful incremental commits from every member, a
  documented branching strategy, GitHub Issues for all work and defects, a PR
  with at least one review for every change (code, skills, Brain), and release
  tags with a changelog.
- AI-generated changes need human review in a PR, and every member must be
  able to explain merged work (AIP-01, AIP-02).
- `AGENTS.md` forbids working on `main` and pushing without being asked.
- PR history check (2026-12-02): PRs #31 to #48 were each merged by their own
  author with no recorded review. Earlier PRs #26, #27 and #30 were merged by
  a different member, also without a recorded GitHub review.

# Branching strategy

| Work | Branch name | Example |
| --- | --- | --- |
| Code for an issue | `Issue-<n>` | `Issue-15` |
| Docs, Brain notes, skills | `docs/<topic>` | `docs/second-brain-structure` |
| Stage deliverable bundle | `stage-<n>-<topic>` | `stage-2-design` |

- Branch from up-to-date `main`; one issue per branch; keep PRs small.
- Link the issue in the PR (`Closes #n`) and list the requirement IDs touched.
- Run the `local-check` skill (`python scripts/local_check.py`) before opening
  a PR; CI repeats the checks.

# Review and merge rules

1. Every PR gets at least one approving GitHub review from a member other
   than the author before merge. The author does not merge their own PR
   without that approval.
2. The reviewer checks the requirement IDs, tests, docs and traceability rows,
   and that any AI-generated part is understood.
3. Use squash or merge commits; never force-push `main`.

# Releases

- Tag the end of each stage on `main`: `v0.1.0` Stage 1, `v0.2.0` Stage 2,
  `v0.3.0` Stage 3, `v1.0.0` final.
- Each tag gets a `CHANGELOG.md` section.

# Related notes

- [[brain/projects/youtube-mcp/overview]]
- [[brain/projects/youtube-mcp/stage-2]]

# Open questions

- Should `main` get branch protection that requires one approval? That is a
  repository-owner setting, so the team must decide.
