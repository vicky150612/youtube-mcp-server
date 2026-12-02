# ADR-0010: local-check runs the server in fixture mode

- **Status:** Proposed (resolves the local-check part of OD-08; needs team acceptance)
- **Date:** 2026-12-02
- **Deciders:** to be confirmed in review
- **Requirements:** SK-04, OD-08, NFR-02, NFR-05.1, TQ-05
- **Issues/PRs:** none yet

## Context

SK-04 must build the project, run the tests, start the local server, invoke
one read-only fetch endpoint and report each step. The SRS prefers that the
endpoint "consumes minimal quota (preferably none, via mock/fixture mode)".
Search has only 100 calls a day and every request costs at least one unit
([[brain/resources/youtube-api/quota-buckets]]). Running live would also need
OAuth clients or an API key on every machine. Skill conventions are in
[[brain/resources/agent-skills/agent-skills-format]].

## Options considered

1. **Live mode with an API key.** Proves Google connectivity, but spends
   quota, needs a secret on each machine, and fails when quota or network is
   unavailable.
2. **Fixture mode** (`--fixtures tests/fixtures/provider.json`). The real
   server, tools and MCP protocol run against synthetic data, with no
   credentials and no quota.

## Decision

Option 2. `scripts/local_check.py` reports five steps: build, tests, start the
fixture server (handshake and `tools/list`), call `get_video_details` on
`Fixture0001`, and the report. Live connectivity is covered separately by the
scheduled `live.yml` workflow with a fixed budget.

## Consequences

- `local-check` works offline and safely on any member's machine and in CI.
- It does not prove that a member's Google credentials work. For that, use
  `python -m youtube_mcp.server --authorise` and `auth_status`, as documented
  in `docs/api/provider.md`.

## Sources

- [[brain/resources/youtube-api/quota-buckets]]
- [[brain/resources/agent-skills/agent-skills-format]]
