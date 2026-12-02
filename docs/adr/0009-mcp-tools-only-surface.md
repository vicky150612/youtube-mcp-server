# ADR-0009: Expose MCP tools only (no resources or prompts) for now

- **Status:** Accepted
- **Date:** 2026-12-02 (proposed), 2026-12-02 (accepted)
- **Deciders:** Vicky (vicky150612)
- **Requirements:** NFR-09, FR-01 to FR-05, SK-05
- **Issues/PRs:** #8, #15; PR #35, #48, #49

## Context

The project brief says the server "shall expose tools, resources, and Agent
Skills". NFR-09 asks for capabilities usable by any MCP client. Today the
server registers ten tools and no resources or prompts. MCP tools are invoked
by the model; resources are data the client application chooses to load, and
client support for them varies
([[brain/resources/mcp/mcp-tools-and-elicitation]]). Agent Skills are
delivered as `skills/` folders ([[brain/resources/agent-skills/agent-skills-format]]).

## Options considered

1. **Tools only.** Every feature works in every tool-capable client, with one
   validated, quota-checked path per feature.
2. **Tools plus read-only resources,** for example `youtube://quota/status`
   and `youtube://proposals/{id}`. This literally matches "resources", but it
   duplicates `get_quota_status` and proposal output, and a resource read must
   pass the same quota and validation rules.
3. **Resources for library data.** This conflicts with the retention rule
   that library snapshots are never stored or cached.

## Decision

Option 1. The server exposes MCP tools only; Agent Skills ship in `skills/`.
This matches the current implementation, avoids duplicating tool results, and
keeps every feature on a single validated and quota-checked path. No MCP
resources or prompts are added.

## Consequences

- No feature depends on resource support in the client.
- If an approved requirement later mandates MCP resources, revisit this
  decision; the current project surface remains tools-only.

## Sources

- [[brain/resources/mcp/mcp-tools-and-elicitation]]
- [[brain/resources/agent-skills/agent-skills-format]]
