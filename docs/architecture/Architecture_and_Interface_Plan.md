# Architecture and Interface Agreement

**Status:** Agreed by all three team members (2026-11-29); updated 2026-12-02 to match the Stage 2 code (pending review)\
**Source:** SRS v1.0\
**Diagrams:** UML, ER and sequence diagrams are in [System_Design.md](System_Design.md)\
**Language:** Python 3.12\
**Models:** Frozen dataclasses\
**Interfaces:** `typing.Protocol`

This document defines the shared interfaces and architectural decisions that all three team members must follow. The SRS is the source of truth; changes to this agreement must be reviewed and recorded.

## Project Module Layout

This layout matches the repository as of 2026-12-02. Do not create a second package named `ytmcp` or use singular `provider/`.

```text
src/youtube_mcp/
  __init__.py
  server.py
  errors.py       # AppError and subclasses (Section 5)
  clock.py        # Clock Protocol + SystemClock (Section 2)
  models/
    __init__.py
    video.py
    channel.py
    library.py
    playlist.py
    analysis.py
    quota.py
    auth.py
  providers/
    __init__.py
    base.py       # YouTubeProvider Protocol
    live.py       # official YouTube API implementation
    fixture.py    # fixture-backed implementation
    cached.py     # CachingProvider wrapper (24-hour public metadata cache)
  services/
    __init__.py
    similarity.py      # SimilarityService + shared pure scoring functions
    recommendation.py  # RecommendationService (FR-03)
    analysis.py        # AnalysisService (FR-04)
    playlist.py        # PlaylistService + ProposalStore (FR-05)
    validation.py      # shared ref/input validation
  auth/
    __init__.py
    oauth.py      # PKCE flow, two-stage (read, then write) authorisation, sign-out
    tokens.py     # OS credential store (fallback: user-only file)
  quota/
    __init__.py
    manager.py
    ledger.py
  cache/
    __init__.py
    store.py      # TTL key/value store used by providers/cached.py
  mcp/
    __init__.py
    tools.py      # the ten MCP tools and the elicitation confirmation
    schemas.py    # success/error envelopes

tests/
  unit/
  integration/
  e2e/
  fixtures/       # synthetic JSON only

skills/           # one Agent Skill per directory
scripts/          # local_check, validate_docs, brain_audit, brain_search, smoke scripts
brain/
docs/
```

**Rule:** Only `providers/live.py` (and `auth/`, for the OAuth flow) communicates with Google/YouTube. Services receive internal models and never process raw API JSON.

**Entry point:** `server.py` parses the command line (`--fixtures`, `--authorise`, `--sign-out`), composes the provider, quota manager and OAuth manager, and calls `mcp/tools.py:register_tools()`, which registers all ten tools. Every tool validates its input with `services/validation.py`.

## 1. Common Data Models

Models are defined under `src/youtube_mcp/models/`. Use frozen dataclasses. Unknown optional values are `None`, not `0` or an empty string. Durations are seconds (`int`) and are parsed by the single tested function `parse_iso8601_duration()`. An unparseable duration produces `duration_s=None`.

### Video and Channel

```python
@dataclass(frozen=True)
class Video:
    video_id: str                 # 11 characters
    title: str
    channel_id: str
    tags: tuple[str, ...] = ()
    available: bool = True         # False if private/deleted/unavailable
    description: str | None = None
    duration_s: int | None = None
    category_id: str | None = None
    language: str | None = None   # BCP-47 primary subtag; never inferred from text
    published_at: datetime | None = None
    channel_title: str | None = None

@dataclass(frozen=True)
class Channel:
    channel_id: str                # UC-prefixed
    title: str
    description: str | None = None
    handle: str | None = None
    topics: tuple[str, ...] = ()
    keywords: tuple[str, ...] = ()
    subscriber_count: int | None = None  # hidden => None
    video_count: int | None = None
    uploads_playlist_id: str | None = None
    recent_uploads: tuple[Video, ...] = ()

@dataclass(frozen=True)
class ScoredVideo:
    video: Video
    score: float                   # 0..1
    reason: str

@dataclass(frozen=True)
class ScoredChannel:
    channel: Channel
    score: float                   # 0..1
    reason: str
```

### User Library Models (FR-03 and FR-04)

```python
@dataclass(frozen=True)
class LikedVideo:
    video: Video
    added_at: datetime | None      # None => unknown timestamp bucket

@dataclass(frozen=True)
class Subscription:
    channel_id: str
    channel_title: str
    subscribed_at: datetime | None

@dataclass(frozen=True)
class PlaylistItem:
    playlist_id: str
    video: Video
    added_at: datetime | None

@dataclass(frozen=True)
class UserPlaylist:
    playlist_id: str
    title: str
    item_count: int | None

@dataclass(frozen=True)
class Library:
    liked: tuple[LikedVideo, ...]
    subscriptions: tuple[Subscription, ...]
    playlists: tuple[UserPlaylist, ...]
    playlist_items: tuple[PlaylistItem, ...]   # items of the playlists above
    truncated: bool = False                    # True if any source hit a read limit
```

`Library` is an in-memory snapshot only; it is never persisted or cached (SRS 6.3 Retention). Liked videos come from the likes playlist when available (gives `added_at`); otherwise `added_at=None`. Each source is read up to a fixed limit (see "Library read limits" in Section 2). `truncated=True` tells FR-03 and FR-04 that the snapshot is partial, and the FR-04 report's `definition` must say so.

### Shared Filters and Period Models

```python
@dataclass(frozen=True)
class Filters:
    max_duration_s: int | None = None
    language: str | None = None

@dataclass(frozen=True)
class Period:
    start: date
    end: date                    # inclusive; start <= end
```

### Engagement Report (FR-04)

The report structure is shared. The analysis feature owner may implement its calculation, but must not change this output structure without team agreement.

```python
@dataclass(frozen=True)
class DurationBucket:
    short_count: int
    medium_count: int
    long_count: int
    unknown_count: int

@dataclass(frozen=True)
class SourceCounts:
    likes: int
    subscriptions: int
    playlist_items: int

@dataclass(frozen=True)
class RankedEntry:
    key: str                      # channel ID or category ID
    label: str | None             # channel title / category name, if known
    distinct_items: int           # ranking value: distinct library items
    sources: SourceCounts         # per-source breakdown (FR-04.1)

@dataclass(frozen=True)
class TrendPoint:
    month: str | None             # "YYYY-MM"; None => unknown-timestamp bucket
    sources: SourceCounts

@dataclass(frozen=True)
class PeriodSummary:
    period: Period | None         # None => whole library (overall)
    totals: SourceCounts
    top_channels: tuple[RankedEntry, ...]
    top_categories: tuple[RankedEntry, ...]
    duration_buckets: DurationBucket
    trend: tuple[TrendPoint, ...] # chronological; unknown bucket last, always present

@dataclass(frozen=True)
class EngagementReport:
    overall: PeriodSummary
    periods: tuple[PeriodSummary, ...]  # zero, one, or two requested periods
    comparison: str | None             # summary when two periods supplied
    definition: str                   # explains what engagement means and which data was used (FR-04.5)
```

Counts must be based on distinct library items and must preserve the separate sources (likes, subscriptions, playlist items) as required by FR-04.1. Trends use like time, playlist-add time, or subscription time as applicable (FR-04.2). Items without a reliable timestamp go in the `month=None` trend point and are excluded from period summaries, never given an invented date. Duration bucket boundaries (short/medium/long) are defined once as constants in `services/analysis.py` and stated in `definition`.

### Playlist Models (FR-05)

```python
@dataclass(frozen=True)
class PlaylistConstraints:
    topic: str                        # 1..200 characters
    total_duration_s: int             # 60..43200
    max_video_s: int                  # >=60 and <= total duration
    language: str | None = None
    allow_unknown_language: bool = False
    tolerance: float = 0.10
    privacy: Literal["private", "unlisted", "public"] = "private"
    seed_video_ids: tuple[str, ...] = ()   # ADR-0012: up to 50; replaces the topic search when set

@dataclass(frozen=True)
class ConstraintCheck:
    name: str                         # e.g. "max_video_length", "total_within_tolerance", "language"
    passed: bool
    detail: str

@dataclass(frozen=True)
class PlaylistProposal:
    proposal_id: str                  # >=128 bits of randomness
    digest: str                       # SHA-256 of canonical proposal content
    owner: str                        # account fingerprint
    constraints: PlaylistConstraints
    videos: tuple[Video, ...]         # ordered and immutable
    total_duration_s: int
    checks: tuple[ConstraintCheck, ...]     # constraint-check report shown to the user (FR-05.4)
    unknown_language: tuple[str, ...]       # video IDs included only because allow_unknown_language=True (flagged)
    write_cost: int
    expires_at: datetime              # creation time + 15 minutes
    skipped_seeds: tuple[str, ...] = ()     # seed IDs that could not be used (ADR-0012)

@dataclass(frozen=True)
class CreatedPlaylist:
    playlist_id: str
    url: str
    added: tuple[str, ...]            # video IDs
    failed: tuple[str, ...]           # video IDs
    analysis: PlaylistAnalysis | None = None   # of the added videos (#65)

@dataclass(frozen=True)
class ShareCount:
    name: str                         # channel title or language code ("unknown")
    videos: int
    duration_s: int

@dataclass(frozen=True)
class PlaylistAnalysis:               # SK-05 step 5; deterministic (NFR-10)
    video_count: int
    total_duration_s: int
    shortest_s: int
    longest_s: int
    mean_s: int
    median_s: int
    channels: tuple[ShareCount, ...]
    languages: tuple[ShareCount, ...]
    checks_passed: int
    checks_total: int
    summary: str
```

**Proposal state:** Proposal content is immutable. Mutable lifecycle state (`proposed`, `creating`, `created`, `partially-created`, `cancelled`, `superseded`, `expired`) is held separately by the proposal store, not inside the frozen `PlaylistProposal`. This avoids changing the proposal whose digest is being verified. The digest covers every field except `proposal_id`, `digest`, and `expires_at`, serialized canonically (sorted keys, UTF-8 JSON). A new proposal from the same owner marks that owner's earlier open proposals `superseded`.

### Quota Models

```python
Bucket = Literal["general", "search", "videos_insert"]

@dataclass(frozen=True)
class QuotaCost:
    general: int = 0        # units from the 10,000/day pool
    search: int = 0         # search.list calls from the 100/day bucket
    videos_insert: int = 0  # SRS CON-02 bucket; tracked, but the product never uploads

@dataclass(frozen=True)
class QuotaStatus:
    general_remaining: int
    search_remaining: int
    resets_at: datetime     # next midnight Pacific Time
    videos_insert_remaining: int = 100
```

SRS CON-02 names three buckets, so the ledger keeps three counters (see `docs/adr/0003-quota-and-cache.md`).

## 2. YouTube Provider Interface

Services receive a `YouTubeProvider` through constructor injection. `LiveProvider` uses the official YouTube Data API. `FixtureProvider` reads synthetic data from `tests/fixtures/`. Methods return internal models and raise application errors defined in Section 5.

```python
class YouTubeProvider(Protocol):
    # Public data
    def get_videos(self, ids: Sequence[str]) -> list[Video]: ...
    # Batch IDs in groups of <=50; missing/private videos may be omitted or returned unavailable.

    def search_videos(
        self, query: str, *, max_results: int = 25, pages: int = 1
    ) -> list[str]: ...  # video IDs; at most 2 pages per tool invocation

    def get_channels(self, ids: Sequence[str]) -> list[Channel]: ...
    def resolve_channel(self, ref: str) -> str: ...  # URL, @handle, or ID -> UC channel ID
    def search_channels(self, query: str, *, max_results: int = 25) -> list[str]: ...
    def get_recent_uploads(self, channel_id: str, n: int = 10) -> list[Video]: ...
    def get_categories(self, region: str = "US") -> dict[str, str]: ...

    # User data (OAuth, youtube.readonly)
    def get_library(self) -> Library: ...
    def account_fingerprint(self) -> str: ...  # stable, non-reversible owner identifier

    # Writes (OAuth youtube scope; called only after explicit confirmation)
    def create_playlist(self, title: str, privacy: str) -> str: ...
    def add_playlist_item(self, playlist_id: str, video_id: str) -> None: ...

    # Authentication
    def auth_status(self) -> AuthStatus: ...
    def ensure_write_scope(self) -> None: ...
    # Stage 2 of incremental authorisation: obtains the `youtube` write grant only when
    # playlist creation starts. Called by PlaylistService.create() only, after the write-quota
    # pre-check and before elicitation. Raises AuthRequiredError if not granted.
    # See "Authorisation stages" below and docs/adr/0002-desktop-oauth-grants.md.
    def sign_out(self) -> None: ...  # revokes and deletes stored tokens
```

```python
@dataclass(frozen=True)
class AuthStatus:                    # models/auth.py
    state: Literal["ok", "needs_authorisation", "expired"]
    scopes: tuple[str, ...]          # granted scopes; empty when not authorised
```

### Authorisation stages

The team chose incremental authorisation in two stages (SRS §3.3, NFR-03.1):

1. **Read stage.** Scope `youtube.readonly`. Granted once with `python -m youtube_mcp.server --authorise` (Desktop loopback flow with PKCE S256). It covers every read tool: FR-01 to FR-04 user data and `get_video_details`.
2. **Write stage.** Scope `youtube`. Requested only when `create_playlist_from_proposal` runs, through `ensure_write_scope()`, never at sign-in. Before any write, the provider checks that the write grant selects the same YouTube channel as the read grant. Missing or declined write consent raises `AuthRequiredError`, and nothing is written.

Google's Desktop flow does not merge scopes into one grant, so each stage is stored as its own refresh token in the OS credential store. `auth_status()` reports the scopes currently granted, and `sign_out()` revokes and deletes both stages. Explicit MCP confirmation (Section 3, step 6) is still required after the write stage.

### Clock

Every component that depends on time (quota reset, proposal expiry, cache TTL) receives a `Clock` through its constructor. Tests use a fake clock and never sleep.

```python
class Clock(Protocol):               # clock.py
    def now(self) -> datetime: ...   # timezone-aware UTC

class SystemClock:
    def now(self) -> datetime: ...
```

### Metadata cache

Caching is a wrapper, not a feature of services: `CachingProvider(inner: YouTubeProvider, store, clock)` in `providers/cached.py` implements `YouTubeProvider` and caches public metadata reads (`get_videos`, `get_channels`, `get_recent_uploads`, `get_categories`, `resolve_channel`) for at most 24 hours. It never caches `get_library`, auth, or write methods. `server.py` composes `CachingProvider(LiveProvider(...))`; services do not know whether a cache is present.

Because cache hits make no API call, workflow quota pre-checks are computed for the worst case (all misses), and cost is recorded only for real API calls (see Quota contract).

### Provider implementation rules

- All Google API calls and raw API response mapping are isolated in `providers/live.py`.
- The fixture provider implements the same Protocol and supports configurable errors and call counting.
- Any new provider method must be added to the Protocol, FixtureProvider, and LiveProvider in the same PR.
- Batch IDs in groups of at most 50.
- Limit `search.list` to at most two pages per tool invocation.

### Quota contract

`QuotaManager.cost_of(op, calls=n) -> QuotaCost` contains the known operation-cost table. Reads use the SRS cost; each `search.list` page consumes one search-call unit; playlist writes use the specified write cost. Unknown operations fail closed with `UnknownCostError`.

Quota is enforced at two levels (`docs/adr/0003-quota-and-cache.md`, `docs/api/provider.md`):

1. **Service pre-check.** Each MCP tool runs inside `with quota.tool_scope():`. Before its first provider call, the service calls `quota.check()` for the full known worst-case workflow cost, counting every cache lookup as a miss. If the check fails, zero provider calls are made.
2. **Per-request reservation.** `LiveProvider` calls `quota.record()` for each HTTP request before sending it. This atomically reserves the cost in the Pacific-day SQLite ledger, so concurrent local workflows share one budget. When Google returns `quotaExceeded`, the provider calls `quota.mark_exhausted(bucket)` before raising `QuotaExceededError`. `tool_scope()` also enforces the two-page `search.list` cap across all provider methods in one tool call.

`FixtureProvider` performs no quota accounting. Quota behaviour is tested by giving services a real `QuotaManager` over a temporary ledger together with the fixture provider, then asserting that `FixtureProvider.calls` is empty after an over-budget pre-check.

```python
class QuotaManager:
    def __init__(self, ledger: QuotaLedger, clock: Clock | None = None, *,
                 general: int = 10_000, search: int = 100, videos_insert: int = 100) -> None: ...
    def cost_of(self, op: str, *, calls: int = 1) -> QuotaCost: ...  # raises UnknownCostError
    def tool_scope(self) -> ContextManager[None]: ...   # one MCP invocation; shared search-page cap
    def check(self, cost: QuotaCost) -> None: ...       # pre-check only; raises OverBudgetError
    def record(self, cost: QuotaCost) -> str: ...       # reserve before dispatch; returns the Pacific day
    def mark_exhausted(self, bucket: Bucket, *, day: str | None = None) -> None: ...
    def status(self) -> QuotaStatus: ...
```

`op` names are the YouTube API method names (`videos.list`, `channels.list`, `playlistItems.list`, `playlists.list`, `subscriptions.list`, `videoCategories.list`, `search.list`, `playlists.insert`, `playlistItems.insert`). The daily reset is midnight Pacific Time.

### Library read limits

`get_library()` reads each source up to a fixed limit, so its worst-case cost is a known constant. That lets FR-03 and FR-04 pre-check the whole workflow (NFR-02.2). The limits are the constants `LIKES_LIMIT`, `SUBSCRIPTIONS_LIMIT`, `PLAYLISTS_LIMIT` and `PLAYLIST_ITEMS_LIMIT` in `providers/live.py` (implemented 2026-12-02):

| Source | Limit | Requests (worst case) | Units |
| --- | --- | --- | --- |
| Own channel (`channels.list?mine=true`) | 1 | 1 | 1 |
| Liked videos: likes playlist (`playlistItems.list`) | 200 items | 4 pages of 50 | 4 |
| Liked videos: fallback `videos.list?myRating=like` (only if the likes playlist is unavailable) | 200 items | 4 pages of 50 | 4 |
| Subscriptions (`subscriptions.list`) | 200 | 4 pages of 50 | 4 |
| Playlists (`playlists.list`) | 20 playlists | 1 page | 1 |
| Playlist items (`playlistItems.list`) | 50 per playlist | 1 page × 20 playlists | 20 |
| Video metadata (`videos.list`) | 200 likes + 1,000 playlist items | 24 batches of 50 | 24 |
| **Total** | | | **58** |

Rules:
- `LIBRARY_READ_COST = 58` general units. Services pre-check it with `quota.check()` before calling `get_library()`. If the check fails, no provider call is made.
- Each source stops at its limit, even if more pages exist. If any source stops early, the provider sets `Library.truncated=True`; it never fails because a library is large.
- The provider still reserves each request before sending it. Because the cost is capped, a pre-check that passed covers the whole read.
- 58 units is under 1% of the 10,000-unit daily budget. The limits keep FR-03/FR-04 responsive, while still giving FR-04 enough history for trends. Change them only with a reviewed PR that updates this table and the constant together.

## 3. Service Interfaces

Services depend on the provider, quota manager, and clock only, plus the shared pure scoring functions. Services do not call each other.

**Inputs are already validated.** The MCP layer calls `services/validation.py` before any service call, so services receive normalized values: an 11-character `video_id`, and for channels either a UC-prefixed ID or an `@handle` (only handles and IDs need `provider.resolve_channel`). Services must not re-parse URLs.

```python
# services/similarity.py — shared pure functions (no provider, no I/O).
# Used by SimilarityService, RecommendationService and PlaylistService; one implementation only.
def score_video(source: Video, candidate: Video) -> tuple[float, str]: ...
def score_channel(source: Channel, candidate: Channel) -> tuple[float, str]: ...

class SimilarityService:
    # FR-01 and FR-02
    def similar_videos(self, video_id: str, n: int = 10) -> list[ScoredVideo]: ...
    def similar_channels(self, channel_ref: str, n: int = 10) -> list[ScoredChannel]: ...
    # channel_ref: UC ID or @handle (already validated)

class RecommendationService:
    # FR-03; imports the module-level score_video (no SimilarityService dependency)
    def recommend(self, n: int = 10, filters: Filters | None = None) -> list[ScoredVideo]: ...

class AnalysisService:
    # FR-04; calculations over Library data
    def analyse(self, periods: Sequence[Period] = ()) -> EngagementReport: ...

class PlaylistService:
    # FR-05; uses the shared video scoring implementation for candidates
    def propose(self, constraints: PlaylistConstraints) -> PlaylistProposal: ...
    def create(self, proposal_id: str, confirm: "ConfirmFn") -> CreatedPlaylist: ...
    def cancel(self, proposal_id: str) -> None: ...

ConfirmFn = Callable[[PlaylistProposal], bool]
```

**Shared similarity implementation:** The module-level functions in `services/similarity.py` are the only scoring implementation (split into a `services/similarity/scoring.py` submodule only if the team later agrees). FR-03 and FR-05 import `score_video` directly rather than depending on a `SimilarityService` instance; do not duplicate scoring logic. Use the SRS 6.3 weights and missing-feature weight renormalization.

**Determinism (NFR-10):** Ranked results are sorted by score descending, then by ID ascending (`video_id` / `channel_id`) to break ties. Scores are rounded to 4 decimal places before sorting and output. Token normalization is fixed (lowercase, Unicode NFKC, split on non-alphanumerics) and does not depend on locale or dictionary order.

### Playlist creation order

`create()` must perform these steps in order:

1. Load proposal and lifecycle state.
2. Reject unknown, expired, modified, foreign-owner, cancelled, superseded, or consumed proposals.
3. Verify the proposal's canonical content digest.
4. Pre-check the full write quota before elicitation or writes.
5. Ensure the `youtube` write scope (`provider.ensure_write_scope()`); if not granted, fail with `AuthRequiredError` and make no writes.
6. Invoke `confirm(proposal)` through MCP elicitation.
7. If confirmation is declined or elicitation is unsupported, fail closed and make no writes; the error's `next_action` offers manual export of the proposal (FR-05.10).
8. Mark the proposal `creating` (so a replay cannot start a second creation), then create the playlist and add items; set the final state to `created` or `partially-created` and report partial failure accurately.

The confirmation function is supplied by `server.py`, which wraps MCP elicitation. A client without elicitation cannot silently proceed.

## 4. MCP Tool Contracts

Tools are thin: validate input, call one service, and serialize the result. No stack traces are returned to users.

Success envelope:

```json
{ "ok": true, "data": {}, "summary": "..." }
```

Error envelope:

```json
{
  "ok": false,
  "error": { "code": "...", "message": "...", "next_action": "..." }
}
```

| Tool                            | Input                                                                  | Success data                                                                     | Service              | `readOnlyHint`  |
| ------------------------------- | ---------------------------------------------------------------------- | -------------------------------------------------------------------------------- | -------------------- | --------------- |
| `find_similar_videos`           | `video_ref: str`, `n: int=10` (1..50)                                  | `results: [{video_id,title,channel,duration_s,score,reason}]`                    | Similarity           | Yes             |
| `find_similar_channels`         | `channel_ref: str`, `n: int=10` (1..50)                                | `results: [{channel_id,title,score,reason}]`                                     | Similarity           | Yes             |
| `recommend_videos`              | `n: int=10` (1..50), `filters?: {max_duration_s?, language?}`          | `results: [{video_id,title,channel,score,reason}]`                               | Recommendation       | Yes             |
| `analyse_engagement`            | `periods?: [{start,end}]` (max 2, ISO dates)                           | `report`                                                                         | Analysis             | Yes             |
| `propose_playlist`              | `topic,total_duration_s,max_video_s,language?,allow_unknown_language?,seed_video_ids?` (1..50) | `proposal: {proposal_id,videos[],total_duration_s,checks[],unknown_language[],seed_video_ids[],skipped_seeds[],write_cost,expires_at,analysis}` | Playlist             | Yes (no writes) |
| `create_playlist_from_proposal` | `proposal_id: str`                                                     | `playlist_id,url,added[],failed[],analysis`                                      | Playlist             | **No**          |
| `cancel_playlist_proposal`      | `proposal_id: str`                                                     | `cancelled: true`                                                                | Playlist             | Yes             |
| `get_video_details`             | `video_ref: str`                                                       | `video`                                                                          | Provider via service | Yes             |
| `auth_status`                   | None                                                                   | `state,scopes`                                                                   | Provider             | Yes             |
| `get_quota_status`              | None                                                                   | `general_remaining,search_remaining,resets_at`                                   | Quota                | Yes             |

Input rules: `video_ref` accepts YouTube watch, `youtu.be`, Shorts URLs, or an 11-character ID. `channel_ref` accepts a channel URL, `@handle`, or UC-prefixed ID. Validate and normalize in the MCP layer with `services/validation.py` before any service or provider call; services receive the normalized `video_id` / `channel_ref` (Section 3).

## 5. Error Handling

One base class in `src/youtube_mcp/errors.py`. Each application error contains `code`, a user-readable `message`, and `next_action`. The MCP layer maps `AppError` to the error envelope. Any unexpected exception becomes `internal_error`; details go to safe logs, never tokens or secrets.

```python
class AppError(Exception):
    code: str
    message: str
    next_action: str
```

| Class                   | Code                      | When                                                        | Retry                                               |
| ----------------------- | ------------------------- | ----------------------------------------------------------- | --------------------------------------------------- |
| `ValidationError`       | `invalid_input`           | Invalid ID/URL/date/constraint; before API calls            | No                                                  |
| `ConstraintError`       | `impossible_constraints`  | Contradictory or unsatisfiable playlist constraints         | No                                                  |
| `NotFoundError`         | `not_found`               | Unknown video/channel/proposal                              | No                                                  |
| `UnavailableError`      | `unavailable`             | Private/deleted/unavailable video                           | No                                                  |
| `InsufficientDataError` | `not_enough_data`         | Empty library or insufficient metadata                      | No                                                  |
| `AuthRequiredError`     | `auth_required`           | Missing/expired token or `invalid_grant`                    | After reauth                                        |
| `ChannelRequiredError`  | `youtube_signup_required` | User has no YouTube channel                                 | No                                                  |
| `QuotaExceededError`    | `quota_exceeded`          | Google quota exceeded; include reset information when known | No                                                  |
| `OverBudgetError`       | `over_budget`             | Local pre-check fails; zero provider calls                  | No                                                  |
| `UnknownCostError`      | `unknown_cost`            | Operation missing from cost table; fail closed              | No                                                  |
| `RateLimitedError`      | `rate_limited`            | HTTP 429 after limited retries                              | No                                                  |
| `ConfirmationError`     | `confirmation_failed`     | Declined/cancelled/unsupported elicitation; no writes       | No                                                  |
| `ProposalStateError`    | `proposal_invalid`        | Expired/modified/foreign/consumed/cancelled proposal        | No                                                  |
| `ForbiddenError`        | `forbidden`               | Google 403, or a write attempted by a read-only provider    | No                                                  |
| `ProviderError`         | `provider_error`          | Other provider/API failure                                  | Depends on specific operation; no unbounded retries |

Google API reason mapping occurs only in `providers/live.py`. Services and MCP tools do not inspect HTTP status codes or Google-specific reason strings.

## 6. Testing Strategy

- **FixtureProvider:** Implements the full `YouTubeProvider` Protocol using synthetic JSON fixtures only. It can be configured to raise each application error.
- **Call counting:** `FixtureProvider.calls` records calls; tests assert zero provider calls for invalid inputs and over-budget workflows.
- **Injectable clock:** Services receive a clock for proposal expiry and quota-reset tests; tests do not wait in real time.
- **Unit tests (pytest):** Scoring, duration parsing, playlist constraints, validation, quota calculations, and model behavior.
- **Integration tests:** Each service tested with FixtureProvider.
- **End-to-end tests:** One flow for each FR-01 to FR-05 through an MCP client harness against the server, using a fake confirmation function where needed.
- **Negative/security tests:** Cover SRS TQ-04 and security requirements, including prompt-injection-like metadata titles that must never cause a write.
- **CI:** Fixture-based tests only. Live API tests run separately on a schedule within SRS NFR-08 limits.
- **Contributor rule:** Any new provider method is added to the Protocol, FixtureProvider, and LiveProvider in the same PR.

## 7. Decisions and Changes

| Date       | Decision/change                                                                                                         | Who agreed          | Issue/PR/ADR |
| ---------- | ----------------------------------------------------------------------------------------------------------------------- | ------------------- | ------------ |
| 2026-11-22 | Initial interface draft: frozen dataclasses, Protocol-based provider, envelope tool responses, quota checks in services | All three members |              |
| 2026-11-22 | Align package structure with initial repository setup (`youtube_mcp`, plural `providers`, folder-based models)          | All three members |              |
| 2026-11-22 | Define shared `Filters`, `Period`, and `EngagementReport` model shapes                                                  | All three members |              |
| 2026-11-22 | Keep proposal content immutable and lifecycle state in the proposal store                                               | All three members |              |
| 2026-11-22 | Centralize reusable similarity scoring so FR-01, FR-02, FR-03, and FR-05 do not duplicate algorithms                    | All three members |              |
| 2026-11-22 | SRS alignment: add `errors.py`/`clock.py` to layout; `Library.playlists`; per-source counts and trend buckets in `EngagementReport`; `checks` and `unknown_language` on `PlaylistProposal` | All three members | #2 |
| 2026-11-22 | `AuthStatus` with scopes; `ensure_write_scope()` and `sign_out()` on the provider; write-scope step in `create()` | All three members | #3, #14, #17 |
| 2026-11-22 | `QuotaManager.mark_exhausted()`; providers report real API calls via `on_api_call` / `on_quota_exceeded` callbacks (superseded by the 2026-11-29 quota row) | All three members | #18 |
| 2026-11-22 | 24-hour cache as a `CachingProvider` wrapper; shared injectable `Clock` | All three members | #19 |
| 2026-11-22 | MCP layer normalizes refs; services take clean IDs; `score_video`/`score_channel` are module-level pure functions; deterministic tie-break by ID | All three members | #7, #9 |
| 2026-11-29 | Stage 1 audit: align quota contract with merged code and ADR (service pre-check plus per-request reservation; replaces the `on_api_call` callback design); three quota buckets; `ForbiddenError` row; mark planned Stage 2 modules; `n` range on all ranking tools; write grant per Desktop OAuth ADR | All three members | PR #26, `docs/adr/0003-quota-and-cache.md`, `docs/adr/0002-desktop-oauth-grants.md` |
| 2026-11-29 | Architecture finalised. Incremental authorisation in two stages: read (`youtube.readonly`) at sign-in, write (`youtube`) only at playlist creation | All three members | `docs/adr/0002-desktop-oauth-grants.md` |
| 2026-11-29 | Fixed library read limits (200 likes, 200 subscriptions, 20 playlists × 50 items); `LIBRARY_READ_COST = 58`; `Library.truncated` flag | All three members | `docs/adr/0003-quota-and-cache.md` |
| 2026-12-02 | Stage 2 sync: module layout matches the code (`recommendation.py`, `mcp/tools.py`, `scripts/`); library read limits and `Library.truncated` implemented in `providers/live.py`; UML diagrams in `System_Design.md`; ADRs renumbered `0001`-`0011` | Pending review | `docs/adr/README.md` |
| 2026-12-03 | Optional `seed_video_ids` on `PlaylistConstraints` and `propose_playlist` (one `videos.list`, 2 G, no search); `skipped_seeds` on `PlaylistProposal` | Pending review | #64, `docs/adr/0012-seeded-playlist-proposals.md` |
| 2026-12-03 | `PlaylistAnalysis` (durations, channels, languages, checks, one-line summary) from the pure `analyse_playlist()`; returned by `propose_playlist` and on `CreatedPlaylist.analysis` | Pending review | #65 |

### Change Process

- Changes to Sections 1–5 require a PR and at least one reviewer.
- Record each agreed change in the table above.
- Significant architectural decisions should also have an ADR in `docs/adr/`.
- This document was agreed by all three team members on 2026-11-29. Later changes follow the process above.
