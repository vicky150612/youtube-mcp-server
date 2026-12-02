# ADR-0002: Two-stage Desktop OAuth grants

- **Status:** Accepted
- **Date:** 2026-11-28 (proposed), 2026-11-29 (accepted by all three members)
- **Deciders:** Jithamanyu404, vicky150612, ChadDadChag
- **Requirements:** NFR-03.1, NFR-03.2, NFR-03.3, FR-05, OD-08
- **Issues/PRs:** #17; PR #26, #39

## Context

Reads (FR-03, FR-04) need `youtube.readonly`; playlist creation (FR-05)
needs `youtube`. Requesting the write scope at sign-in breaks least
privilege (NFR-03.1). Google's Desktop loopback flow does not support
incremental authorisation inside one grant
([[brain/resources/youtube-api/desktop-oauth]]). Testing-mode refresh tokens
expire after seven days
([[brain/resources/youtube-api/oauth-testing-expiry]]).

## Options considered

1. **One grant with `youtube` at sign-in.** Simplest, but every read session
   holds write power.
2. **Two separate grants: read at sign-in, write only when creation starts.**
   Least privilege, at the cost of two Desktop clients and two refresh tokens.

## Decision

Option 2, using the Desktop loopback flow with PKCE S256.

1. **Read stage.** `youtube.readonly`, granted with
   `python -m youtube_mcp.server --authorise`.
2. **Write stage.** `youtube`, requested by `ensure_write_scope()` only when
   `create_playlist_from_proposal` runs.

Before any write, the provider checks that both grants select the same
YouTube channel. Refresh tokens live in the native OS credential store; POSIX
also supports an opt-in user-only file. `--sign-out` revokes and deletes both
grants. Explicit MCP confirmation ([ADR-0004](0004-elicitation-bound-confirmation.md))
remains a separate step before any mutation.

## Consequences

- A user who never creates a playlist never grants write access.
- `invalid_grant` (revocation or the 7-day expiry) clears the slot and returns
  `auth_required` with re-authorisation steps instead of failing opaquely.
- Setup needs two Desktop OAuth clients, documented in `docs/api/provider.md`.

## Sources

- [[brain/resources/youtube-api/desktop-oauth]]
- [[brain/resources/youtube-api/oauth-testing-expiry]]
