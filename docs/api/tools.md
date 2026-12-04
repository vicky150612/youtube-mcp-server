# MCP Tool Reference

User and developer reference for the ten MCP tools (SE-07, NFR-11). The
contracts come from `src/youtube_mcp/mcp/tools.py` and
`src/youtube_mcp/services/validation.py`. For setup and live mode, see the
[README](../../README.md) and [provider.md](provider.md). For the design, see
[System_Design.md](../architecture/System_Design.md).

Integer and boolean arguments must be real JSON integers and booleans.
Values such as `"5"`, `2.0`, `"yes"` or `1` for a boolean are rejected by the
MCP layer before any validation or provider call (defect D-05).

## Connecting a client

The server speaks MCP (protocol `2026-07-28`) over stdio. Register it with
any MCP client that can launch a local command, for example:

```json
{
  "mcpServers": {
    "youtube": {
      "command": "C:/path/to/youtube-mcp-server/.venv/Scripts/python.exe",
      "args": ["-m", "youtube_mcp.server", "--fixtures", "tests/fixtures/provider.json"],
      "cwd": "C:/path/to/youtube-mcp-server"
    }
  }
}
```

Drop `--fixtures ...` for live mode once the environment variables in
[provider.md](provider.md) are set and `python -m youtube_mcp.server --authorise`
has granted read access. Playlist creation also needs a client that supports
MCP form elicitation.

### Demo client

The Stage 4 demo uses `scripts/demo_client.py`
([ADR-0014](../adr/0014-demo-client.md)), a terminal client on the official
MCP SDK that supports elicitation:

1. Install the project (`python -m pip install -c constraints.txt -e ".[dev]"`).
2. Start it from the repository root:
   `python scripts/demo_client.py --fixtures tests/fixtures/provider.json`.
   Omit `--fixtures` for live mode after `--authorise`.
   In live mode, the client forwards the `YOUTUBE_*` settings from its
   PowerShell environment to the server subprocess.
3. At `mcp>`, type a tool name and JSON arguments, for example
   `get_video_details {"video_ref": "Fixture0001"}`. Type `quit` to stop.
4. `create_playlist_from_proposal` prints the server's question; only typing
   `yes` creates the playlist. Add `--no-elicitation` to show that creation
   then fails closed.

Lines can be piped from a file to replay a demo script:
`python scripts/demo_client.py --fixtures tests/fixtures/provider.json < demo.txt`.

## Response envelope

Every tool returns structured content:

```json
{ "ok": true, "data": { "...": "..." }, "summary": "Similar videos ranked by score." }
```

```json
{ "ok": false, "error": { "code": "invalid_input", "message": "...", "next_action": "..." } }
```

Error codes are listed at the end of this page. No tool returns stack traces,
tokens or raw API responses.

## Tools

Quota is the worst case checked before the first YouTube call, in general
units (G) and `search.list` calls (S). Fixture mode uses no quota. Cache hits
cost nothing.

### `find_similar_videos(video_ref, n=10)` (FR-01, read-only)

| Parameter | Type | Rules |
| --- | --- | --- |
| `video_ref` | string | 11-character ID, or a `youtube.com/watch?v=`, `youtu.be/` or `youtube.com/shorts/` URL; at most 2,048 characters |
| `n` | integer | 1 to 50 |

**Data:** `results: [{video_id, title, channel, duration_s, score, reason}]`,
sorted by score, then video ID. The source video is excluded.
**Quota:** 3 G + 2 S.
**Errors:** `invalid_input`, `unavailable` (private or deleted source),
`over_budget`, `quota_exceeded`, `rate_limited`.

### `find_similar_channels(channel_ref, n=10)` (FR-02, read-only)

| Parameter | Type | Rules |
| --- | --- | --- |
| `channel_ref` | string | `UC...` channel ID, `@handle`, or a `youtube.com/channel/UC...` or `youtube.com/@handle` URL |
| `n` | integer | 1 to 50 |

**Data:** `results: [{channel_id, title, score, reason}]`; the source channel
is excluded.
**Quota:** `6 + 3n` G (+1 for a handle) + 2 S; with `n=10` that is 36 G + 2 S.
**Errors:** `invalid_input`, `not_found`, `not_enough_data`, `over_budget`,
`quota_exceeded`.

### `recommend_videos(n=10, filters=None)` (FR-03, read-only, needs sign-in)

| Parameter | Type | Rules |
| --- | --- | --- |
| `n` | integer | 1 to 50 |
| `filters` | object | optional `{"max_duration_s": int, "language": "en"}`; when a language is set, videos with unknown language are excluded |

**Data:** `results: [{video_id, title, channel, score, reason}]`. The reason
cites the liked video, subscription or playlist it came from. Videos already
in the library are excluded, and watch history is never used.
**Quota:** 58 G for the library read, plus the candidate searches (at most 2 S).
**Errors:** `auth_required`, `not_enough_data` (empty library), `over_budget`.

### `analyse_engagement(periods=None)` (FR-04, read-only, needs sign-in)

| Parameter | Type | Rules |
| --- | --- | --- |
| `periods` | array | optional; at most 2 items of `{"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}`, inclusive, with start on or before end |

**Data:** `report: {overall, periods[], comparison, definition}`. Each summary
contains totals, top channels, top categories, duration buckets and a monthly
trend with an unknown bucket. `definition` explains the measure
([ADR-0007](../adr/0007-engagement-definition.md)) and says when a capped
library read made counts a lower bound.
**Quota:** 59 G (library read plus categories).
**Errors:** `invalid_input`, `auth_required`, `over_budget`.

### `propose_playlist(topic, total_duration_s, max_video_s, language=None, allow_unknown_language=False, seed_video_ids=None)` (FR-05, makes no changes)

| Parameter | Type | Rules |
| --- | --- | --- |
| `topic` | string | 1 to 200 characters |
| `total_duration_s` | integer | 60 to 43,200 (12 h) |
| `max_video_s` | integer | at least 60 and at most `total_duration_s` |
| `language` | string | optional language code, such as `en` |
| `allow_unknown_language` | boolean | include videos with no language metadata (they are flagged) |
| `seed_video_ids` | list of strings | optional, 1 to 50 video IDs or watch, `youtu.be` or Shorts URLs, such as the `find_similar_videos` results; duplicates are dropped |

**Data:** `proposal: {proposal_id, videos[{video_id, title, channel, duration_s, language}], total_duration_s, checks[{name, passed, detail}], unknown_language[], seed_video_ids[], skipped_seeds[], write_cost, expires_at, analysis}`.
`analysis` is described under [Playlist analysis](#playlist-analysis).
The total is within ±10% of the request
([ADR-0008](../adr/0008-playlist-tolerance-and-language.md)). The proposal
expires after 15 minutes, and a newer proposal supersedes it.

Without seeds, candidates come from a topic search. With `seed_video_ids`
([ADR-0012](../adr/0012-seeded-playlist-proposals.md)), candidates are the
seed videos only, read with one `videos.list` call and taken in the order
given; no search is made and `topic` is used only as the playlist title.
Private, deleted, unavailable, unknown-duration, too-long or wrong-language
seeds are listed in `skipped_seeds` rather than failing the call.
**Quota:** 3 G + 2 S; with `seed_video_ids`, 2 G and no search.
**Errors:** `invalid_input`, `impossible_constraints` (with an explanation),
`auth_required`, `over_budget`.

### `create_playlist_from_proposal(proposal_id)` (FR-05, **writes**)

| Parameter | Type | Rules |
| --- | --- | --- |
| `proposal_id` | string | exactly as returned by `propose_playlist` |

The server first checks the proposal, write quota, account and write grant.
It then asks the user through MCP elicitation. The question names the
playlist, every video, the proposal ID, the digest and the quota cost, and
warns that titles are untrusted. The playlist is created only when the user
accepts with `confirm: true`.
**Data:** `{playlist_id, url, added[], failed[], analysis}`. Partial failures
are listed in `failed`; `analysis` covers only the videos in `added`.
**Quota:** `53 + 50 x videos` G; for example, 10 videos cost 553 G.
**Errors:** `confirmation_failed` (declined, cancelled, or a client without
elicitation; `next_action` carries a manual export), `proposal_invalid`
(expired, used, cancelled, superseded, modified or another account's),
`not_found`, `auth_required` (write consent missing), `youtube_signup_required`,
`over_budget`, `provider_error`.

### Playlist analysis

Both playlist results carry a short analysis for step 5 of the
`video-to-playlist` skill (SK-05). It is computed from the proposal on the
server, with no API calls and no quota, and is deterministic (NFR-10).

`analysis: {video_count, total_duration_s, shortest_s, longest_s, mean_s, median_s, channels[{name, videos, duration_s}], languages[{name, videos, duration_s}], checks_passed, checks_total, summary}`

- Mean and median are rounded to whole seconds.
- `channels` and `languages` are sorted by number of videos, then by name. A
  video with no language metadata counts under `unknown`.
- `summary` is one plain-text line, for example
  `3 videos, 12:00 total (3:00 to 5:00 each, median 4:00); 2 channels; languages: en 3; 3 of 3 checks passed.`

### `cancel_playlist_proposal(proposal_id)` (FR-05, local only)

**Data:** `{cancelled: true}`. The proposal can never be created afterwards.
**Quota:** none. **Errors:** `not_found`, `proposal_invalid`.

### `get_video_details(video_ref)` (read-only)

Public metadata for one video, used by `local-check` and `video-to-playlist`.
**Data:** `{video_id, title, channel_id, channel_title, description, tags, duration_s, category_id, language, published_at, available}`.
**Quota:** 1 G. **Errors:** `invalid_input`, `unavailable`.

### `auth_status()` (read-only)

**Data:** `{state: "ok" | "needs_authorisation" | "expired", scopes[]}`.
**Quota:** none.

### `get_quota_status()` (read-only)

**Data:** `{general_remaining, search_remaining, videos_insert_remaining, resets_at}`.
These are locally tracked counters for the configured Google project; they
reset at midnight Pacific. **Quota:** none.

## Error codes

| Code | Meaning | What to do |
| --- | --- | --- |
| `invalid_input` | A parameter failed validation; no API call was made | Fix the value named in the message |
| `impossible_constraints` | The playlist constraints cannot be met | Relax duration, length or language |
| `not_found` | Unknown video, channel or proposal | Check the reference |
| `unavailable` | Private, deleted or unavailable video | Use another video |
| `not_enough_data` | Empty library or too little metadata | Like or save more videos, or use FR-01 |
| `auth_required` | Missing, expired or revoked grant | Run `python -m youtube_mcp.server --authorise` |
| `youtube_signup_required` | The account has no YouTube channel | Create a channel, then retry |
| `quota_exceeded` | Google reports the daily quota is used up | Wait for the reset time in the message |
| `over_budget` | The local pre-check refused the workflow; zero calls were made | Wait for the reset or use a smaller `n` |
| `unknown_cost` | An operation has no known cost; refused | Report a bug |
| `rate_limited` | Google rate limiting after bounded retries | Retry later |
| `confirmation_failed` | The playlist was not confirmed; nothing was written | Confirm in the client, or use the manual export |
| `proposal_invalid` | The proposal cannot be used | Generate a fresh proposal |
| `forbidden` | Google refused the operation | Check account permissions |
| `provider_error` | Another YouTube API failure | Retry later; check YouTube before re-creating |
| `internal_error` | Unexpected server error (details only in safe logs) | Report a bug |

## Developer notes

- Add a tool in `mcp/tools.py`: validate with `services/validation.py`, call
  one service, and wrap the call in `schemas.run_tool`. Mark it `READ_ONLY` or
  `WRITE`.
- Add an e2e test in `tests/e2e/test_workflows.py` and a row in this page and
  in [traceability.md](../traceability.md).
- Any new YouTube operation needs a cost in `QuotaManager.cost_of`; unknown
  operations fail closed.
