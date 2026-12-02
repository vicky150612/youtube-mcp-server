# ADR-0008: Playlist duration tolerance and unknown-language handling

- **Status:** Proposed (records the defaults merged in PR #46; resolves OD-06; needs team acceptance)
- **Date:** 2026-12-02
- **Deciders:** to be confirmed in review
- **Requirements:** FR-05, AC-05.1, AC-05.2, AC-05.6, OD-06, FR-03
- **Issues/PRs:** #13; PR #46

## Context

AC-05.2 requires the total duration to be "within the agreed tolerance" and
each video to match the language constraint "or be flagged if language is
unknown". Neither value was agreed (OD-06). Many videos have no
`defaultAudioLanguage` or `defaultLanguage`, and the system must never infer
language from text
([[brain/resources/youtube-api/similarity-metadata-fields]]). The proposal
must show the user an honest constraint check before confirmation
([[brain/projects/youtube-mcp/playlist-confirmation-safety]]).

## Options considered

1. **Exact total duration.** Usually impossible with whole videos, so most
   requests would fail.
2. **A fixed ±10% tolerance with unknown-language videos excluded unless the
   user opts in.** Predictable, and it keeps the language promise by default.
3. **A best-effort total with no bound.** It can silently miss the user's
   time budget.

## Decision

Option 2.

- `PlaylistConstraints.tolerance` defaults to `0.10`; the total must fall
  within `total ± 10%`.
- When a language is requested, a video with unknown language is excluded by
  default. It is included only if `allow_unknown_language=true`, and then it
  is listed in `unknown_language` and flagged in the checks.
- If the candidates cannot meet the constraints, the result is an
  `impossible_constraints` explanation, never a playlist that violates them
  (AC-05.6).
- FR-03 language filters follow the same rule: unknown is excluded when a
  language is requested.

## Consequences

- A proposal always passes its own checks, or it is not returned.
- Requests in languages with sparse metadata may fail until the user allows
  unknown-language videos. The error message suggests doing so.

## Sources

- [[brain/projects/youtube-mcp/playlist-confirmation-safety]]
- [[brain/resources/youtube-api/similarity-metadata-fields]]
- [[brain/resources/algorithms/content-based-recommendation]]
