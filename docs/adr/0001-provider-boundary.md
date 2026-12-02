# ADR-0001: Provider boundary for all YouTube access

- **Status:** Accepted
- **Date:** 2026-11-28 (proposed), 2026-11-29 (accepted by all three members)
- **Deciders:** Jithamanyu404, vicky150612, ChadDadChag
- **Requirements:** SE-06, NFR-07, NFR-01, NFR-08.1, TQ-02, TQ-05
- **Issues/PRs:** #3, #5, #16; PR #26, #31, #37, #38

## Context

All five features depend on the YouTube Data API v3, which is quota-limited
and needs OAuth. CI must run offline against fixtures (TQ-05), and services
must be testable without the network (NFR-07). The API methods, batching
rules and error reasons the system needs are summarised in
[[brain/resources/youtube-api/api-methods]].

## Options considered

1. **Services call the Google client library directly.** Fewer layers, but
   raw JSON and Google error reasons spread through every service, and tests
   need HTTP mocking everywhere.
2. **A `YouTubeProvider` Protocol with live and fixture implementations.**
   One adapter owns HTTP and error mapping; services see internal models only.

## Decision

Option 2. Services receive the `YouTubeProvider` Protocol (`providers/base.py`)
through constructor injection and work only with the frozen models.
`LiveProvider` (`providers/live.py`) owns every HTTP request, raw-response
mapping and Google error-reason mapping. `FixtureProvider` supplies synthetic
data, configurable errors and a call log. `CachingProvider` wraps any provider.
A new provider method is added to the Protocol and every implementation in the
same PR.

## Consequences

- Services and MCP tools are tested offline. `FixtureProvider.calls` proves
  that invalid or over-budget requests make zero provider calls.
- `httpx` is the only HTTP dependency; no unofficial YouTube library can
  appear without touching `live.py`, which keeps NFR-01 reviewable.
- Every Protocol change touches three classes, which slows large API changes.

## Sources

- [[brain/resources/youtube-api/api-methods]]
- [Architecture and Interface Plan, Section 2](../architecture/Architecture_and_Interface_Plan.md)
