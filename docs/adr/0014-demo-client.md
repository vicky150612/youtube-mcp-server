# ADR-0014: Demo client for Stage 4

- **Status:** Accepted
- **Date:** 2026-12-03 (accepted 2026-12-04)
- **Deciders:** Jithamanyu (Jithamanyu404)
- **Approved by:** Shashank Peddi (`vicky150612`), 2026-12-04
- **Requirements:** NFR-09, FR-05, NFR-04, SK-05, SE-03, OD-02
- **Issues/PRs:** #73 (this ADR); Stage 4 demo

## Context

Stage 4 is a live demo of FR-01 to FR-05 and the `video-to-playlist` skill.
OD-02 asks which MCP client runs it. The hard requirement is FR-05: the
server creates a playlist only after **form elicitation** bound to the exact
proposal, and a client without elicitation fails closed
([ADR-0004](0004-elicitation-bound-confirmation.md),
[[brain/projects/youtube-mcp/playlist-confirmation-safety]],
[[brain/resources/mcp/mcp-tools-and-elicitation]]). A demo client that cannot
show the question can never demonstrate creation.

Other facts:

- The server uses the official MCP Python SDK over stdio and negotiates
  protocol `2026-07-28` ([ADR-0006](0006-python-mcp-sdk-stdio.md)). Its
  confirmation uses the SDK's `Resolve`/`Elicit` support, so the client must
  implement the same elicitation flow for that protocol revision.
- Live mode spends real quota: search is limited to 100 calls a day
  ([[brain/resources/youtube-api/quota-buckets]]), so rehearsals should run on
  fixtures, and the live run should be short and scripted.
- Testing-mode tokens expire after seven days, so the demo machine must be
  re-authorised shortly before the demo
  ([[brain/resources/youtube-api/oauth-testing-expiry]]).
- The terminal client is the supported primary demo client. A desktop AI
  client is optional and must pass the fixture-based elicitation check before
  it is used for the SK-05 portion.

## Options considered

1. **A desktop AI client only.** The most natural demo of the skill, but its
   elicitation support for this protocol revision is unverified, it cannot be
   tested in CI, and a client update before the demo could break FR-05.
2. **MCP Inspector or a similar developer tool.** Shows raw requests well, but
   it is another separately versioned tool whose elicitation support for this
   protocol revision the team would have to verify by hand.
3. **A small terminal client on the official SDK
   (`scripts/demo_client.py`), plus an AI client for SK-05 only if it passes
   the same acceptance check.** The terminal client uses the exact SDK
   version pinned in `constraints.txt`, so elicitation support is guaranteed
   and tested in CI. It shows every confirmation question verbatim and only
   the presenter's typed `yes` accepts it.

## Decision

Option 3.

- **Primary demo client:** `scripts/demo_client.py`. It starts the server
  over stdio, runs the tool calls typed (or piped from a demo script), shows
  each elicitation question and accepts only `yes`. `--no-elicitation` shows
  the fail-closed path. `tests/e2e/test_demo_client.py` covers accept,
  decline, no elicitation and a real stdio run.
- **SK-05 with an AI client:** allowed only if the client passes this
  acceptance check during rehearsal, on fixtures: it lists the ten tools,
  `propose_playlist` returns a proposal, and `create_playlist_from_proposal`
  shows the server's question and creates nothing when declined. Record the
  client and version in the Stage 4 rehearsal notes. If no AI client passes,
  the skill's five steps are shown with the terminal client.
- Rehearse on fixtures; run the live part once, after re-authorising.

## Consequences

- FR-05 confirmation can always be demonstrated, and CI catches a break in
  the demo client before the demo.
- The terminal client is less polished than a desktop AI client, and it does
  not run the skill by itself: the presenter types the five SK-05 calls (a
  piped demo script makes this repeatable).
- Choosing an AI client for SK-05 is deferred to a rehearsal check, not
  assumed. Follow-up: the `brain-ingest` note on client elicitation support,
  and the Stage 4 demo script.

## Sources

- [[brain/projects/youtube-mcp/playlist-confirmation-safety]]
- [[brain/resources/mcp/mcp-tools-and-elicitation]]
- [[brain/resources/youtube-api/quota-buckets]]
- [[brain/resources/youtube-api/oauth-testing-expiry]]
