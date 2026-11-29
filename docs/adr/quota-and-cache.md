# Quota and public metadata cache

Status. Accepted by the team on 2026-11-29. Proposed on 2026-11-28.

Atomically reserve each request against a Pacific-day SQLite ledger.
Maintain three counters and reject unknown costs before dispatch. Service
preflight uses the worst-case known workflow cost. The wrapper stores
public metadata in memory for up to 24 hours. Authenticated library
snapshots are never stored.

Library reads are capped per source so that their worst case is a known
constant (`LIBRARY_READ_COST = 58` general units): 200 likes, 200
subscriptions, 20 playlists and 50 items per playlist. A capped read
returns a snapshot marked `truncated`. The full table is in the
architecture plan under "Library read limits".

[[brain/resources/youtube-api/api-retention]]

[[brain/resources/youtube-api/quota-buckets]]
