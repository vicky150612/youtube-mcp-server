# ADR-0009: Expose MCP tools only (no resources or prompts) for now

- **Status:** Proposed (needs a team decision before Stage 3)
- **Date:** 2026-12-02
- **Deciders:** to be confirmed in review
- **Requirements:** NFR-09, FR-01 to FR-05, SK-05
- **Issues/PRs:** none yet; open an issue when the team decides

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

Proposed: Option 1 for Stage 2. Agent Skills ship in `skills/`. Before Stage 3
the team either accepts this ADR or adopts Option 2 with two read-only
resources: quota status and proposal by ID. Neither resource needs YouTube
calls.

## Consequences

- No feature depends on resource support in the client.
- If an assessor reads "resources" strictly, Option 2 is a small, low-risk
  addition: two handlers over existing services, plus tests.

## Sources

- [[brain/resources/mcp/mcp-tools-and-elicitation]]
- [[brain/resources/agent-skills/agent-skills-format]]
