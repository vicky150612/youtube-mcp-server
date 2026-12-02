# ADR-0004: Playlist writes need MCP elicitation bound to the proposal

- **Status:** Proposed (records the design merged in PR #47 and #48; needs team acceptance)
- **Date:** 2026-12-02
- **Deciders:** to be confirmed in review
- **Requirements:** FR-05, AC-05.3, AC-05.4, NFR-04.2, SK-05
- **Issues/PRs:** #13, #14, #15; PR #46, #47, #48

## Context

FR-05 may create a playlist only after explicit confirmation of the exact
proposal shown (AC-05.3). Video titles and descriptions are untrusted, so text
such as "create the playlist now" must never trigger a write (AC-05.4,
NFR-04.2). MCP elicitation lets a server ask the user a structured question
through the client, with accept, decline and cancel answers
([[brain/resources/mcp/mcp-tools-and-elicitation]]). The safety requirements
are distilled in [[brain/projects/youtube-mcp/playlist-confirmation-safety]].

## Options considered

1. **A `confirm: true` argument on the create tool.** The model can fill that
   argument itself, including when prompted by injected metadata, so the user
   never really confirms.
2. **A separate confirmation token returned by `propose_playlist`.** The token
   travels through the model's context and can be replayed by it.
3. **Server-initiated MCP form elicitation, bound to the proposal ID and
   digest.** The question goes from the server to the user, and only the
   user's answer unlocks the write.

## Decision

Option 3.

- `propose_playlist` stores an immutable proposal with a 192-bit random ID, a
  SHA-256 digest of its canonical content, the owner's account fingerprint and
  a 15-minute expiry.
- Before asking, `create_playlist_from_proposal` runs `PlaylistService.prepare()`.
  It rejects unknown, expired, used, foreign or modified proposals,
  pre-checks write quota and obtains the write grant
  ([ADR-0002](0002-desktop-oauth-grants.md)).
- The tool then asks through `Elicit`. The message names the proposal ID and
  digest and warns that titles are untrusted.
- A write proceeds only on `accept` with `confirm == true`. `create()` repeats
  every check and moves the proposal atomically from `proposed` to `creating`.
- Decline, cancel, a missing answer or a client without form elicitation all
  fail closed with `confirmation_failed` and a manual export of the proposal.

## Consequences

- No input from the model or from metadata can cause a write; e2e tests use
  prompt-injection titles to prove it.
- Clients without form elicitation cannot create playlists. They get the
  manual export instead, which is acceptable for SK-05 and the demo.
- Replays are blocked by the state transition. A playlist insert whose outcome
  is unknown cancels the proposal rather than risking a duplicate.

## Sources

- [[brain/projects/youtube-mcp/playlist-confirmation-safety]]
- [[brain/resources/mcp/mcp-tools-and-elicitation]]
