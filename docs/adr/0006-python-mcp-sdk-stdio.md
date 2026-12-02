# ADR-0006: Python 3.12, the official MCP Python SDK and stdio transport

- **Status:** Proposed (records the stack used since PR #1 and #26; resolves OD-01; needs team acceptance)
- **Date:** 2026-12-02
- **Deciders:** to be confirmed in review
- **Requirements:** NFR-09, OD-01, NFR-08, SK-04
- **Issues/PRs:** #8; PR #1, #26, #35

## Context

OD-01 left the language, framework, MCP SDK and tooling open. The server must
work with any MCP client (NFR-09), run on each member's machine (SK-04), and
use MCP elicitation for playlist confirmation
([[brain/resources/mcp/mcp-tools-and-elicitation]]). OAuth for an installed
application uses the Desktop loopback flow
([[brain/resources/youtube-api/desktop-oauth]]).

## Options considered

1. **TypeScript with the official MCP TypeScript SDK.** Mature SDK, but the
   team's testing and data-handling experience is in Python.
2. **Python 3.12 with the official MCP Python SDK (`mcp` 2.x) over stdio.**
   Official SDK with tools and elicitation, plus pytest, ruff and `httpx`.
3. **A remote HTTP MCP server.** Needs hosting and server-side token storage
   for user OAuth tokens, which raises the security scope with no benefit for
   a single-user tool.

## Decision

Option 2. Python `>=3.12,<3.13`, `mcp>=2,<3` (MCP protocol `2026-07-28`),
local stdio transport, `httpx` for HTTP, `keyring` for tokens, `platformdirs`
for state, frozen dataclasses for models and `typing.Protocol` for
interfaces. Tooling: pytest (unit, integration and e2e markers), ruff with a
pinned rule set, `python -m build`, and gitleaks in GitHub Actions.

## Consequences

- Any MCP client that launches a local command can use the server; there is no
  hosting and no shared token store.
- One interpreter version (3.12) keeps CI and members' machines identical.
  Members with other versions must create a 3.12 virtual environment.
- Open dependency ranges (`mcp<3`) can break CI on a new release. A lock or
  constraints file is a known follow-up.

## Sources

- [[brain/resources/mcp/mcp-tools-and-elicitation]]
- [[brain/resources/youtube-api/desktop-oauth]]
