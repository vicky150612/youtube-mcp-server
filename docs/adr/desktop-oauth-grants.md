# Desktop OAuth grants

Status. Accepted by the team on 2026-11-29. Proposed on 2026-11-28.

Decision. Use incremental authorisation in two stages.

1. Read stage. `youtube.readonly`, granted at sign-in through the Desktop
   loopback flow with PKCE S256.
2. Write stage. `youtube`, requested only when playlist creation starts.

Google's Desktop flow does not support incremental authorisation within a
single grant. Each stage is therefore a separate grant with its own refresh
token. Before any write, the provider verifies that both grants select the
same YouTube channel. Explicit MCP confirmation is still a separate step
before mutation.

Native credential stores hold refresh tokens. POSIX also supports opt-in
user-only file storage. Sign-out revokes and deletes both grants.

[[brain/resources/youtube-api/desktop-oauth]]
