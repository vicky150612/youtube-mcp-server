---
title: Strict and lax argument types for MCP tools
created: 2026-12-03
source:
  - "Pydantic docs, Strict Mode: https://pydantic.dev/docs/validation/latest/concepts/strict_mode/ (accessed 2026-12-03; no version shown on the page)"
  - "Pydantic docs, Conversion Table: https://pydantic.dev/docs/validation/latest/concepts/conversion_table/ (accessed 2026-12-03)"
  - "Probe of the YouTube MCP server with mcp 2.3.0 on 2026-12-03 (defect D-05 in docs/testing/README.md)"
requirements: [NFR-04, TQ-04]
issues: [77]
---

# Summary

The MCP Python SDK validates tool arguments with Pydantic, which coerces types
by default ("lax mode"). The project's own validation is strict, but it only
runs after Pydantic. Declaring tool parameters with Pydantic's strict types
keeps the strictness at the MCP boundary.

# Key findings

## Source-grounded findings

- Lax is the default. Pydantic "will attempt to coerce values to the desired
  type when possible"; in strict mode it will "error if the data is not of the
  correct type" (Strict Mode page, introduction).
- In lax mode an `int` field accepts a numeric string such as `"5"`, a float
  only if it is an exact integer (`2.0` but not `2.5`), and a `bool`. In strict
  mode only `int` is accepted and "bool is explicitly forbidden"
  (Conversion Table, `int` rows).
- In lax mode a `bool` field accepts the strings `'0'`, `'off'`, `'f'`,
  `'false'`, `'n'`, `'no'`, `'1'`, `'on'`, `'t'`, `'true'`, `'y'`, `'yes'`
  (case-insensitive), the ints `0` and `1`, and the floats `0.0` and `1.0`
  (Conversion Table, `bool` rows). The int and bool rules are the same for
  Python and JSON input.
- Strict mode can be set per field (`StrictInt`, `StrictBool`,
  `Field(strict=True)`, `Annotated[..., Strict()]`), per model
  (`ConfigDict(strict=True)`) or per validation call (`strict=True`)
  (Strict Mode page, "Strict mode can be enabled in various ways").

## Interpretation for YouTube MCP

- The 2026-12-03 probe matched the docs: `n="5"` returned five results, and
  `allow_unknown_language="yes"` opted in to unknown-language videos even
  though `validation.playlist_constraints` rejects anything but a real bool.
  That is defect D-05.
- Tool parameters that are integers or booleans should be typed `StrictInt`
  or `StrictBool` in `mcp/tools.py`. Free-form `dict[str, Any]` arguments
  (`filters`, `periods`) are not coerced, and `validation` checks them.

# Relevance to YouTube MCP

NFR-04 requires that invalid input never reaches a service or provider. An
opt-in flag that a string like `"yes"` can switch on weakens the
unknown-language rule of [ADR-0008](../../../docs/adr/0008-playlist-tolerance-and-language.md).
The fix and its regression tests are tracked in #77.

# Decisions or implications

- Strict types on every scalar tool parameter (done in #77,
  `tests/e2e/test_strict_arguments.py`).
- A wrong type is now a protocol-level tool error (`isError`) instead of the
  `invalid_input` envelope. Clients get a validation message in either case.

# Related notes

- [[brain/resources/mcp/mcp-tools-and-elicitation]]
- [[brain/projects/youtube-mcp/playlist-confirmation-safety]]

# Open questions

- Should wrong-type arguments also be reported in the `invalid_input`
  envelope, for consistency with range errors? That would mean typing the
  parameters `Any` and losing the JSON Schema types.
