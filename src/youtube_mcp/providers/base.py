"""The provider boundary between application services and YouTube.

See ``docs/architecture/Architecture_and_Interface_Plan.md`` Section 2 and
``docs/adr/0001-provider-boundary.md``. This module must not import Google client
libraries or deal with raw API responses; that belongs in ``providers/live.py``.
"""

from collections.abc import Sequence
from typing import Protocol

from youtube_mcp.models import AuthStatus, Channel, Library, Video

# Worst-case general units for one get_library() call under the fixed library read
# limits (plan Section 2, "Library read limits"; docs/adr/0003-quota-and-cache.md).
# Services pre-check this before calling get_library(). Change it only together
# with the limits table in a reviewed PR.
LIBRARY_READ_COST = 58


class YouTubeProvider(Protocol):
    """All YouTube operations used by application services.

    Services type against this Protocol only and receive an implementation
    (``LiveProvider``, ``FixtureProvider``, or ``CachingProvider``) through
    constructor injection.

    Rules every implementation follows:

    - Returns internal models from ``youtube_mcp.models`` (or plain IDs and
      dicts where annotated), never raw YouTube API payloads.
    - Raises ``youtube_mcp.errors.AppError`` subclasses for expected failures
      (for example ``NotFoundError``, ``AuthRequiredError``,
      ``QuotaExceededError``, ``RateLimitedError``), never transport or
      Google client exceptions.
    - Sends ID lookups to the API in batches of at most 50 IDs per request.
    - Uses at most 2 ``search.list`` pages per MCP tool invocation.
    - Stays quota-unaware at the interface: no method takes or returns quota
      information. Services pre-check workflow cost with ``QuotaManager``
      before calling the provider. ``LiveProvider`` reserves each request
      internally, and other implementations do no quota accounting.
    - Any new method is added here, to ``FixtureProvider``, and to
      ``LiveProvider`` in the same change.
    """

    # Public data

    def get_videos(self, ids: Sequence[str]) -> list[Video]:
        """Return metadata for ``ids``, requested in batches of at most 50.

        Missing or private videos may be omitted or returned as unavailable.
        """
        ...

    def search_videos(self, query: str, *, max_results: int = 25, pages: int = 1) -> list[str]:
        """Return video IDs that match ``query``.

        Each page is one ``search.list`` call; at most 2 pages per tool call.
        """
        ...

    def get_channels(self, ids: Sequence[str]) -> list[Channel]:
        """Return metadata for channel ``ids``, in batches of at most 50."""
        ...

    def resolve_channel(self, ref: str) -> str:
        """Resolve a channel URL, ``@handle``, or ID to a ``UC...`` channel ID.

        Raises ``NotFoundError`` if the reference matches no channel.
        """
        ...

    def search_channels(self, query: str, *, max_results: int = 25) -> list[str]:
        """Return channel IDs that match ``query`` (one ``search.list`` page)."""
        ...

    def get_recent_uploads(self, channel_id: str, n: int = 10) -> list[Video]:
        """Return up to ``n`` of the channel's most recent uploads."""
        ...

    def get_categories(self, region: str = "US") -> dict[str, str]:
        """Return a mapping of video category ID to title for ``region``."""
        ...

    # User data (OAuth read grant, ``youtube.readonly``)

    def get_library(self) -> Library:
        """Return the signed-in user's library, read up to the fixed limits.

        Sets ``Library.truncated`` when a source stops at its limit instead of
        failing. Raises ``AuthRequiredError`` without a read grant.
        """
        ...

    def account_fingerprint(self) -> str:
        """Return a stable, non-reversible identifier for the account owner."""
        ...

    # Writes (OAuth ``youtube`` grant; called only after explicit confirmation)

    def create_playlist(self, title: str, privacy: str) -> str:
        """Create a playlist and return its ID.

        Only call after quota pre-check, ``ensure_write_scope()``, and explicit
        user confirmation of the proposal.
        """
        ...

    def add_playlist_item(self, playlist_id: str, video_id: str) -> None:
        """Append ``video_id`` to ``playlist_id`` (same preconditions as above)."""
        ...

    # Authentication

    def auth_status(self) -> AuthStatus:
        """Report the authorisation state and the scopes currently granted."""
        ...

    def ensure_write_scope(self) -> None:
        """Obtain the ``youtube`` write grant (stage 2 of incremental authorisation).

        Called by ``PlaylistService.create()`` only, after the write-quota
        pre-check and before elicitation. Raises ``AuthRequiredError`` if the
        grant is missing or declined, or selects a different channel than the
        read grant.
        """
        ...

    def sign_out(self) -> None:
        """Revoke and delete stored tokens for both authorisation stages."""
        ...
