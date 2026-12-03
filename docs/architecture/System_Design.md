# System Design and UML

**Status:** Stage 2 design document (SE-02), proposed 2026-12-02 for team review\
**Covers:** FR-01 to FR-05, NFR-01 to NFR-11, SK-01 to SK-05\
**Companion documents:** the [Architecture and Interface Plan](Architecture_and_Interface_Plan.md)
(exact models, Protocol signatures, tool contracts, error table) and the
[ADRs](../adr/README.md) (why each major choice was made)

This document explains how the system is built and shows it in UML. It
describes the code on `main` as of 2026-12-02. Where it summarises a
contract, the Interface Plan is authoritative. Diagrams use Mermaid, which
renders on GitHub and in Obsidian.

## 1. Goals and constraints

| Driver | Design response | Requirement |
| --- | --- | --- |
| Official YouTube Data API v3 only; no related-videos endpoint | One HTTP adapter (`LiveProvider`); similarity computed locally from metadata | NFR-01, FR-01, FR-02 |
| 10,000 general units/day, 100 `search.list` calls/day | Quota pre-check before any call, per-request reservation in a SQLite ledger, 24-hour public metadata cache, at most 2 search pages per tool call | NFR-02 |
| Writes only after explicit confirmation; untrusted metadata | Proposal/confirm split; MCP elicitation bound to proposal ID and digest | FR-05, NFR-04.2 |
| Minimum OAuth scopes; 7-day Testing-mode tokens | Two-stage grants: read at sign-in, write only at playlist creation; OS credential store | NFR-03 |
| Testable offline, deterministic | Provider Protocol with a fixture implementation; injected clock; deterministic ranking | NFR-07, NFR-08, NFR-10 |
| Any MCP client | Local stdio server built on the official MCP Python SDK; no client-specific code | NFR-09 |

## 2. System context

```mermaid
flowchart LR
    user([Authorised YouTube user])
    dev([Team developer])
    client["AI client<br/>(any MCP-compatible client)"]
    server["YouTube MCP Server<br/>(this system, local stdio process)"]
    google["Google OAuth 2.0<br/>(Desktop loopback + PKCE)"]
    yt["YouTube Data API v3<br/>(official REST API)"]
    gh["GitHub Actions CI<br/>(fixtures only)"]

    user -- "natural-language requests,<br/>confirmation answers" --> client
    client -- "MCP tools/call, elicitation<br/>(JSON-RPC over stdio)" --> server
    server -- "HTTPS: reads, playlist writes" --> yt
    server -- "HTTPS: consent, token refresh, revoke" --> google
    dev -- "PRs" --> gh
    gh -- "tests against FixtureProvider,<br/>no YouTube access" --> server
```

Out of scope (SRS 2.4): watch history, scraping or unofficial APIs, video
downloads, and editing or deleting existing playlists.

## 3. Logical architecture (layers)

```mermaid
flowchart TB
    subgraph MCP["MCP layer: src/youtube_mcp/mcp, server.py"]
        tools["tools.py<br/>10 tools: validate, call one service, envelope"]
        schemas["schemas.py<br/>success/error envelopes"]
        elicit["Resolve/Elicit confirmation<br/>(create_playlist_from_proposal)"]
    end
    subgraph SVC["Service layer: src/youtube_mcp/services"]
        val["validation.py<br/>refs, dates, constraints"]
        sim["similarity.py<br/>SimilarityService + pure scoring"]
        rec["recommendation.py<br/>RecommendationService"]
        ana["analysis.py<br/>AnalysisService"]
        pl["playlist.py<br/>PlaylistService + ProposalStore"]
    end
    subgraph INFRA["Infrastructure"]
        quota["quota/<br/>QuotaManager + QuotaLedger (SQLite)"]
        cache["cache/ + providers/cached.py<br/>TTLStore, CachingProvider"]
        auth["auth/<br/>OAuthManager, token stores"]
        clock["clock.py<br/>Clock"]
    end
    subgraph PROV["Provider boundary: src/youtube_mcp/providers"]
        proto["base.py<br/>YouTubeProvider Protocol"]
        live["live.py<br/>LiveProvider (only HTTP code)"]
        fix["fixture.py<br/>FixtureProvider (tests, local-check)"]
    end
    models[("models/<br/>frozen dataclasses")]

    tools --> val
    tools --> sim & rec & ana & pl
    tools --> schemas
    elicit --> pl
    sim & rec & ana & pl --> proto
    sim & rec & ana & pl --> quota
    pl --> clock
    proto -.implemented by.-> live & fix & cache
    cache --> live
    live --> quota
    live --> auth
    SVC --- models
    PROV --- models
```

Dependency rules (checked in review; see [ADR-0001](../adr/0001-provider-boundary.md)):

1. MCP tools validate input, call exactly one service and serialise. They hold no algorithms.
2. Services depend on the `YouTubeProvider` Protocol, `QuotaManager` and `Clock`. They never call each other; FR-03 and FR-05 reuse the pure functions in `similarity.py`.
3. Only `providers/live.py` and `auth/` talk to Google. Raw JSON and Google error reasons never leave `live.py`.
4. Models are frozen dataclasses shared by every layer.

## 4. Deployment

```mermaid
flowchart LR
    subgraph PC["User's computer"]
        subgraph CP["AI client process"]
            mc["MCP client"]
        end
        subgraph SP["python -m youtube_mcp.server (Python 3.12)"]
            app["MCP server + services"]
            mem[("In memory:<br/>TTL cache (24 h, public metadata),<br/>ProposalStore (15 min proposals),<br/>Library snapshots (never stored)")]
        end
        ledger[("quota-PROJECT.sqlite3<br/>user state dir (platformdirs)")]
        keyring[("OS credential store<br/>Windows Credential Manager / macOS Keychain /<br/>Secret Service; opt-in protected file on POSIX")]
        cfg["Desktop OAuth client JSON files<br/>outside the repository"]
    end
    google[("Google OAuth")]
    yt[("YouTube Data API v3")]

    mc <-- "stdio JSON-RPC (MCP 2026-07-28)" --> app
    app --- mem
    app -- "BEGIN IMMEDIATE reservations" --> ledger
    app -- "refresh tokens (read, write slots)" --> keyring
    app -. "reads at startup" .-> cfg
    app -- HTTPS --> google
    app -- HTTPS --> yt
```

Modes: `--fixtures <file>` (synthetic data, in-memory ledger, no network),
`--authorise` (read consent only), `--sign-out` (revoke and delete both
grants), and live server mode (default). Live mode needs the environment
variables in [docs/api/provider.md](../api/provider.md).

## 5. Static structure

### 5.1 Provider, services and infrastructure (class diagram)

```mermaid
classDiagram
    direction LR
    class YouTubeProvider {
        <<Protocol>>
        +get_videos(ids) list~Video~
        +search_videos(query, max_results, pages) list~str~
        +get_channels(ids) list~Channel~
        +resolve_channel(ref) str
        +search_channels(query, max_results) list~str~
        +get_recent_uploads(channel_id, n) list~Video~
        +get_categories(region) dict
        +get_library() Library
        +account_fingerprint() str
        +create_playlist(title, privacy) str
        +add_playlist_item(playlist_id, video_id)
        +auth_status() AuthStatus
        +ensure_write_scope()
        +sign_out()
    }
    class LiveProvider {
        -quota: QuotaManager
        -oauth: OAuthManager
        -http: httpx.Client
        -_request(op, auth, params)
        -_items(op, pages, state)
        -_capped(op, limit, state)
    }
    class FixtureProvider {
        +data: dict
        +calls: list
        +from_json(path)$
    }
    class CachingProvider {
        -inner: YouTubeProvider
        -store: TTLStore
    }
    class QuotaManager {
        +cost_of(op, calls) QuotaCost
        +tool_scope()
        +check(cost)
        +record(cost) str
        +mark_exhausted(bucket, day)
        +status() QuotaStatus
    }
    class QuotaLedger {
        +connection: sqlite3.Connection
        +transaction()
    }
    class OAuthManager {
        +authorise()
        +ensure_write_scope()
        +token(write) str
        +sign_out()
    }
    class TokenStore {
        <<interface>>
        +load(slot)
        +save(slot, token)
        +delete(slot)
    }
    class SimilarityService {
        +similar_videos(video_id, n) list~ScoredVideo~
        +similar_channels(channel_ref, n) list~ScoredChannel~
    }
    class RecommendationService {
        +recommend(n, filters) list~ScoredVideo~
    }
    class AnalysisService {
        +analyse(periods) EngagementReport
    }
    class PlaylistService {
        +propose(constraints) PlaylistProposal
        +prepare(proposal_id) PlaylistProposal
        +create(proposal_id, confirm) CreatedPlaylist
        +cancel(proposal_id)
    }
    class ProposalStore {
        +add(proposal)
        +get(proposal_id)
        +transition(id, expected, new) bool
        +set_state(id, new)
    }
    class Clock {
        <<Protocol>>
        +now() datetime
    }

    YouTubeProvider <|.. LiveProvider
    YouTubeProvider <|.. FixtureProvider
    YouTubeProvider <|.. CachingProvider
    CachingProvider o--> YouTubeProvider : wraps
    LiveProvider --> QuotaManager : reserves each request
    LiveProvider --> OAuthManager
    OAuthManager --> TokenStore
    TokenStore <|.. KeyringTokenStore
    TokenStore <|.. ProtectedFileTokenStore
    QuotaManager --> QuotaLedger
    QuotaManager --> Clock
    SimilarityService --> YouTubeProvider
    RecommendationService --> YouTubeProvider
    AnalysisService --> YouTubeProvider
    PlaylistService --> YouTubeProvider
    SimilarityService --> QuotaManager
    RecommendationService --> QuotaManager
    AnalysisService --> QuotaManager
    PlaylistService --> QuotaManager
    PlaylistService *--> ProposalStore
    PlaylistService --> Clock
```

### 5.2 Domain model (class diagram)

```mermaid
classDiagram
    direction TB
    class Video {
        video_id: str (11 chars)
        title: str
        channel_id: str
        tags: tuple
        available: bool
        description: str?
        duration_s: int?
        category_id: str?
        language: str?
        published_at: datetime?
        channel_title: str?
    }
    class Channel {
        channel_id: str (UC...)
        title: str
        description: str?
        handle: str?
        topics: tuple
        keywords: tuple
        subscriber_count: int?
        video_count: int?
        uploads_playlist_id: str?
    }
    class ScoredVideo {
        score: float
        reason: str
    }
    class ScoredChannel {
        score: float
        reason: str
    }
    class Library {
        truncated: bool
    }
    class LikedVideo {
        added_at: datetime?
    }
    class Subscription {
        channel_id
        channel_title
        subscribed_at?
    }
    class UserPlaylist {
        playlist_id
        title
        item_count?
    }
    class PlaylistItem {
        playlist_id
        added_at?
    }
    class PlaylistConstraints {
        topic
        total_duration_s
        max_video_s
        language?
        allow_unknown_language
        tolerance = 0.10
        privacy = private
        seed_video_ids: tuple
    }
    class PlaylistProposal {
        proposal_id (192-bit random)
        digest (SHA-256)
        owner (account fingerprint)
        total_duration_s
        write_cost
        expires_at
        unknown_language: tuple
        skipped_seeds: tuple
    }
    class ConstraintCheck {
        name
        passed
        detail
    }
    class CreatedPlaylist {
        playlist_id
        url
        added
        failed
    }
    class EngagementReport {
        comparison?
        definition
    }
    class PeriodSummary {
        period?
    }
    class RankedEntry {
        key
        label?
        distinct_items
    }
    class TrendPoint {
        month?
    }
    class DurationBucket {
        short
        medium
        long
        unknown
    }
    class SourceCounts {
        likes
        subscriptions
        playlist_items
    }
    class QuotaCost {
        general
        search
        videos_insert
    }
    class QuotaStatus {
        general_remaining
        search_remaining
        videos_insert_remaining
        resets_at
    }
    class AuthStatus {
        state
        scopes
    }

    Channel o-- "0..*" Video : recent_uploads
    ScoredVideo --> Video
    ScoredChannel --> Channel
    Library *-- "0..200" LikedVideo
    Library *-- "0..200" Subscription
    Library *-- "0..20" UserPlaylist
    Library *-- "0..1000" PlaylistItem
    LikedVideo --> Video
    PlaylistItem --> Video
    PlaylistProposal *-- PlaylistConstraints
    PlaylistProposal *-- "1..*" Video : ordered videos
    PlaylistProposal *-- "1..*" ConstraintCheck
    EngagementReport *-- PeriodSummary : overall
    EngagementReport *-- "0..2" PeriodSummary : periods
    PeriodSummary *-- "0..10" RankedEntry : top_channels / top_categories
    PeriodSummary *-- DurationBucket
    PeriodSummary *-- "1..*" TrendPoint
    RankedEntry *-- SourceCounts
    TrendPoint *-- SourceCounts
    PeriodSummary *-- SourceCounts : totals
```

Unknown values are `None`, never `0` or `""`. The library limits (200 likes,
200 subscriptions, 20 playlists, 50 items each) set `Library.truncated` when
a source has more ([ADR-0003](../adr/0003-quota-and-cache.md)).

### 5.3 Persistent and in-memory data (ER diagram)

Only the quota ledger and OAuth refresh tokens persist. Proposals, cache
entries and library snapshots live only in memory, and library data is never
cached (SRS 6.3).

```mermaid
erDiagram
    QUOTA_LEDGER {
        TEXT day PK "Pacific date, YYYY-MM-DD"
        TEXT bucket PK "general | search | videos_insert"
        INTEGER count "units or calls reserved"
    }
    TOKEN_SLOT {
        TEXT service PK "youtube-mcp:<client_id>"
        TEXT slot PK "read | write"
        TEXT refresh_token "secret; OS store only"
    }
    PROPOSAL_RECORD {
        TEXT proposal_id PK
        TEXT digest "SHA-256 of canonical content"
        TEXT owner "account fingerprint"
        TEXT state "proposed .. expired"
        DATETIME expires_at "created + 15 min"
    }
    PROPOSAL_VIDEO {
        TEXT proposal_id FK
        INTEGER position
        TEXT video_id
    }
    CACHE_ENTRY {
        TEXT key PK "method + ids"
        BLOB value "public metadata only"
        DATETIME stored_at "TTL <= 24 h"
    }
    GOOGLE_PROJECT {
        TEXT project_id PK "YOUTUBE_QUOTA_PROJECT"
    }

    GOOGLE_PROJECT ||--o{ QUOTA_LEDGER : "one ledger file per project"
    GOOGLE_PROJECT ||--|{ TOKEN_SLOT : "read and write Desktop clients"
    PROPOSAL_RECORD ||--|{ PROPOSAL_VIDEO : "ordered, immutable"
```

`QUOTA_LEDGER` is the real SQLite table (`quota/ledger.py`); the other
entities are logical views of in-memory structures and the OS credential
store.

## 6. Dynamic behaviour

### 6.1 FR-01 similar videos (read path, quota pre-check, cache)

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant C as MCP client
    participant T as tools.find_similar_videos
    participant V as validation
    participant S as SimilarityService
    participant Q as QuotaManager
    participant P as CachingProvider
    participant L as LiveProvider
    participant Y as YouTube API

    U->>C: "Find videos like youtu.be/abc..."
    C->>T: tools/call {video_ref, n}
    T->>V: video_id(video_ref)
    alt malformed reference
        V-->>T: ValidationError
        T-->>C: {ok:false, code: invalid_input} (zero provider calls)
    end
    T->>S: similar_videos(video_id, n)
    S->>Q: tool_scope() + check(worst case: 3 videos.list, 2 search.list)
    alt over budget
        Q-->>S: OverBudgetError
        S-->>T: error (zero provider calls)
    end
    S->>P: get_videos([video_id])
    P->>L: cache miss
    L->>Q: record(1 general unit)
    L->>Y: GET videos.list
    Y-->>L: JSON
    L-->>P: Video
    S->>P: search_videos(query from title/tags, pages<=2)
    P->>L: (search is never cached)
    L->>Q: record(1 search call per page)
    L->>Y: GET search.list
    S->>P: get_videos(candidate ids, batches of 50)
    S->>S: score_video() per candidate, rank by score desc then id
    S-->>T: list[ScoredVideo]
    T-->>C: {ok:true, data:{results}, summary}
```

FR-02 follows the same path with `resolve_channel`, `search_channels`,
`get_channels` and `get_recent_uploads`.

### 6.2 FR-03 and FR-04 library workflows

```mermaid
sequenceDiagram
    autonumber
    participant T as tools.recommend_videos / analyse_engagement
    participant S as RecommendationService / AnalysisService
    participant Q as QuotaManager
    participant L as LiveProvider
    participant A as OAuthManager
    participant Y as YouTube API

    T->>S: recommend(n, filters) / analyse(periods)
    S->>Q: check(LIBRARY_READ_COST = 58 units [+ search for FR-03])
    S->>L: get_library()
    L->>A: token(read)
    alt no grant or invalid_grant (7-day Testing expiry)
        A-->>L: AuthRequiredError
        L-->>T: {code: auth_required, next_action: run --authorise}
    end
    loop each source, capped (likes 200, subs 200, playlists 20 x 50 items)
        L->>Q: record(1)
        L->>Y: GET playlistItems / subscriptions / playlists .list
    end
    L->>Y: GET videos.list (metadata, batches of 50)
    L-->>S: Library (truncated = true if any cap was hit)
    alt FR-03
        S->>S: build interest profile, search candidates, exclude library videos, score
    else FR-04
        S->>S: aggregate by channel, category, month and duration, compare periods
    end
    S-->>T: ranked videos / EngagementReport (definition notes truncation)
```

### 6.3 FR-05 propose a playlist

```mermaid
sequenceDiagram
    autonumber
    participant C as MCP client
    participant T as tools.propose_playlist
    participant V as validation
    participant S as PlaylistService
    participant Q as QuotaManager
    participant P as YouTubeProvider
    participant D as ProposalStore

    C->>T: {topic, total_duration_s, max_video_s, language?}
    T->>V: constraints(...)
    V-->>T: PlaylistConstraints or invalid_input
    T->>S: propose(constraints)
    S->>Q: check(search + videos.list worst case)
    S->>P: search_videos(topic), get_videos(candidates)
    S->>S: filter by max length and language, score, select to total +/- 10%
    alt cannot satisfy constraints
        S-->>T: ConstraintError (impossible_constraints, with explanation)
    end
    S->>P: account_fingerprint()
    S->>D: add(proposal with digest, owner, expires_at = now + 15 min)
    Note over D: earlier open proposals of the same owner become superseded
    S-->>T: PlaylistProposal (videos, checks, write_cost)
    T-->>C: proposal shown to the user. Nothing is written
```

### 6.4 FR-05 create after explicit confirmation

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant C as MCP client
    participant T as tools.create_playlist_from_proposal
    participant S as PlaylistService
    participant D as ProposalStore
    participant Q as QuotaManager
    participant P as LiveProvider
    participant Y as YouTube API

    C->>T: tools/call {proposal_id}
    T->>S: prepare(proposal_id)
    S->>D: load: unknown / expired / not proposed / digest mismatch?
    alt invalid proposal
        S-->>T: proposal_invalid (no writes)
    end
    S->>Q: check(write cost: 50 + 50 x videos + channel checks)
    S->>P: account_fingerprint() == proposal.owner
    S->>P: ensure_write_scope() (write grant, same channel)
    alt client has no form elicitation
        T-->>C: confirmation_failed + manual export (no writes)
    end
    T->>C: elicitation/create (message names proposal id and digest)
    C->>U: "Create exactly this playlist? Titles are untrusted metadata."
    U-->>C: accept + confirm=true / decline / cancel
    C-->>T: ElicitationResult
    alt declined, cancelled or confirm != true
        T-->>C: confirmation_failed + manual export (no writes)
    else accepted
        T->>S: create(proposal_id, confirm)
        S->>S: prepare() again (repeats every check)
        S->>D: transition(proposed -> creating) (blocks replays)
        S->>P: create_playlist(topic, private)
        P->>Y: POST playlists.insert (50 units)
        loop each video in order
            S->>P: add_playlist_item(id, video)
            P->>Y: POST playlistItems.insert (50 units)
        end
        S->>D: set_state(created | partially-created)
        S-->>T: CreatedPlaylist {url, added[], failed[]}
        T-->>C: ok + honest partial-failure report
    end
```

Text inside video titles or descriptions can never stand in for step 11: only
the user's elicitation answer, bound to this proposal's ID and digest,
unlocks a write ([ADR-0004](../adr/0004-elicitation-bound-confirmation.md)).

### 6.5 Two-stage OAuth

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant CLI as youtube_mcp.server --authorise
    participant O as OAuthManager
    participant G as Google OAuth
    participant K as OS credential store

    U->>CLI: run once
    CLI->>O: authorise() (scope youtube.readonly)
    O->>G: open browser, loopback redirect, PKCE S256
    G-->>O: code -> refresh token (read grant)
    O->>K: save(slot=read)
    Note over U,K: later, only when create_playlist_from_proposal runs
    O->>G: ensure_write_scope() (scope youtube, separate Desktop client)
    G-->>O: refresh token (write grant)
    O->>K: save(slot=write)
    O->>O: verify read and write grants select the same channel
    Note over O,G: invalid_grant (revoked or 7-day expiry) clears the slot and<br/>returns auth_required with re-authorisation instructions
```

### 6.6 Quota decision (activity diagram)

```mermaid
flowchart TD
    start([Tool invoked]) --> scope[Open tool_scope: search-page counter = 0]
    scope --> cost{Every operation in<br/>the workflow has a known cost?}
    cost -- no --> unk[UnknownCostError: fail closed, zero calls]
    cost -- yes --> pre{Worst-case cost <= remaining<br/>general AND search budget?}
    pre -- no --> over[OverBudgetError: zero calls]
    pre -- yes --> pcall[Provider call]
    pcall --> hit{Cache hit?}
    hit -- yes --> next
    hit -- no --> reserve[record: BEGIN IMMEDIATE, add cost to Pacific-day row]
    reserve --> send[HTTPS request]
    send --> resp{Google response}
    resp -- quotaExceeded --> exh[mark_exhausted bucket, QuotaExceededError with reset time]
    resp -- 429 --> rl[bounded retry, then RateLimitedError]
    resp -- ok --> next{More calls in workflow?}
    next -- yes --> pcall
    next -- no --> done([Return result])
```

### 6.7 Proposal lifecycle (state diagram)

```mermaid
stateDiagram-v2
    [*] --> proposed: propose()
    proposed --> superseded: newer proposal by same owner
    proposed --> expired: 15 min elapsed (checked on use)
    proposed --> cancelled: cancel()
    proposed --> creating: confirmed create() (atomic transition)
    creating --> created: all items added
    creating --> partially_created: some items failed
    creating --> proposed: playlists.insert failed before reaching Google
    creating --> cancelled: insert outcome unknown (never retry, avoids duplicates)
    created --> [*]
    partially_created --> [*]
    cancelled --> [*]
    expired --> [*]
    superseded --> [*]
```

## 7. Cross-cutting design

### Errors
Every failure is an `AppError` subclass with `code`, `message` and
`next_action`, mapped once to the error envelope. Unexpected exceptions become
`internal_error` without stack traces or secrets. The full table is in the
Interface Plan, Section 5.

### Security
- **Secrets:** OAuth client files and tokens stay outside the repository. Refresh tokens live in the OS store, access tokens only in memory, and CI runs gitleaks.
- **Least privilege:** `youtube.readonly` for all reads; `youtube` only at write time ([ADR-0002](../adr/0002-desktop-oauth-grants.md)).
- **Untrusted metadata:** titles are sanitised for display and treated as data. The confirmation text says so, and tests inject "create the playlist now" titles.
- **Input validation:** every tool argument is validated before any provider call. Tests assert zero calls for invalid input.

### Determinism (NFR-10)
Scores are rounded to 4 decimals. Ties sort by ID ascending. Token
normalisation is fixed (NFKC, lowercase, split on non-alphanumerics). The clock
is injected.

### Similarity method (FR-01, FR-02, FR-03, FR-05)
Weighted Jaccard over normalised token counts per feature, combined with
fixed weights and renormalised when a feature is missing
([ADR-0005](../adr/0005-similarity-scoring.md)).

### MCP surface
The server currently exposes tools only. The project brief also mentions
resources, so [ADR-0009](../adr/0009-mcp-tools-only-surface.md) (status:
Proposed, needs a team decision) records keeping a tools-only surface for now
and the alternative of read-only resources. Agent Skills ship in `skills/` for
the client to load.

## 8. Agent Skills and the Second Brain

```mermaid
flowchart LR
    subgraph Skills["skills/ (Agent Skills format)"]
        ingest[brain-ingest SK-01]
        refine[brain-refine SK-02]
        query[brain-query SK-03]
        lc[local-check SK-04]
        v2p["video-to-playlist SK-05"]
    end
    subgraph Brain["brain/ PARA vault"]
        idx[index.md]
        log[log.md]
        notes[(projects / areas / resources / inbox / archive)]
    end
    subgraph Tools["scripts/"]
        audit[brain_audit.py]
        search[brain_search.py]
        check[local_check.py]
        vd[validate_docs.py]
    end
    ingest -- writes notes, updates --> idx & log & notes
    refine -- uses --> audit
    refine -- moves, merges, relinks --> notes
    query -- uses --> search
    query -- cites --> notes
    query -- drafts --> adr[docs/adr/*.md]
    lc -- runs --> check
    check -- starts --> fixture[fixture-mode MCP server]
    v2p -- "get_video_details, find_similar_videos, propose_playlist (seeds), create, analysis" --> mcpserver[MCP server FR-01, FR-05]
    vd -. CI gate .-> Brain & Skills
```

## 9. Requirement coverage

| Requirement | Design element | Diagram |
| --- | --- | --- |
| FR-01, FR-02 | `SimilarityService`, provider search and metadata | 6.1 |
| FR-03 | `RecommendationService` over `Library` | 6.2 |
| FR-04 | `AnalysisService`, `EngagementReport` | 5.2, 6.2 |
| FR-05 | `PlaylistService`, `ProposalStore`, elicitation | 6.3, 6.4, 6.7 |
| NFR-02 | `QuotaManager`, `QuotaLedger`, `CachingProvider`, library limits | 5.3, 6.6 |
| NFR-03 | `OAuthManager`, token stores, two-stage grants | 4, 6.5 |
| NFR-04 | `validation.py`, digest-bound elicitation | 6.1, 6.4 |
| NFR-07 | `YouTubeProvider` Protocol | 3, 5.1 |
| NFR-09 | stdio MCP server, tools only | 2, 4 |
| SK-01 to SK-05 | `skills/`, `scripts/` | 8 |

The full requirement, issue, PR, test, skill and note chain is in
[docs/traceability.md](../traceability.md).
