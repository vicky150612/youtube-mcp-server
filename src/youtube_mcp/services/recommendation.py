"""FR-03 personalised recommendations from the user's YouTube library.

The interest profile uses only liked videos, subscriptions and playlists
(FR-03.2, BR-02). Watch history is never read, requested or promised (FR-03.5);
the provider interface has no way to obtain it. Candidates are scored with the
shared ``score_video`` from ``services/similarity.py``; there is no second
scoring implementation.
"""

import re
from collections import Counter
from dataclasses import dataclass

from youtube_mcp.auth.oauth import READ_SCOPE, WRITE_SCOPE
from youtube_mcp.errors import AuthRequiredError, InsufficientDataError
from youtube_mcp.models import Filters, Library, QuotaCost, ScoredVideo, Video
from youtube_mcp.providers.base import LIBRARY_READ_COST
from youtube_mcp.services.similarity import (
    CANDIDATE_BATCHES, SEARCH_RESULTS, build_query, keywords, rank, score_video,
    search_candidates, tokens, tokens_of, total_cost,
)

__all__ = ["RecommendationService"]

MAX_LABEL_CHARS = 60
_CONTROL = re.compile(r"[\x00-\x1f\x7f]+")


@dataclass(frozen=True)
class _Interest:
    """One profile entry: a library video (or a subscription as a pseudo-video)."""

    video: Video
    label: str  # e.g. 'liked video "Title"'


def _label(text: str) -> str:
    text = _CONTROL.sub(" ", text).strip()
    return text if len(text) <= MAX_LABEL_CHARS else text[:MAX_LABEL_CHARS - 1].rstrip() + "…"


def _profile(library: Library) -> list[_Interest]:
    playlists = {p.playlist_id: p.title for p in library.playlists}
    entries, seen = [], set()
    for item in library.liked:
        if item.video.available and item.video.video_id not in seen:
            seen.add(item.video.video_id)
            entries.append(_Interest(item.video, f'liked video "{_label(item.video.title)}"'))
    for item in library.playlist_items:
        if item.video.available and item.video.video_id not in seen:
            seen.add(item.video.video_id)
            title = _label(playlists.get(item.playlist_id, "a playlist"))
            entries.append(_Interest(
                item.video, f'video "{_label(item.video.title)}" in your playlist "{title}"'))
    for sub in library.subscriptions:
        pseudo = Video("", sub.channel_title, sub.channel_id)
        entries.append(_Interest(pseudo, f'your subscription "{_label(sub.channel_title)}"'))
    return entries


def _queries(library: Library, profile: list[_Interest]) -> list[str]:
    videos = [e.video for e in profile if e.video.video_id]
    terms = keywords(tokens_of(t for v in videos for t in (v.title, *v.tags)), 6)
    titles, counts = {}, Counter()
    for video in videos:
        counts[video.channel_id] += 1
        if video.channel_title:
            titles.setdefault(video.channel_id, video.channel_title)
    for sub in library.subscriptions:
        counts[sub.channel_id] += 1
        titles.setdefault(sub.channel_id, sub.channel_title)
    named = sorted((cid for cid in counts if titles.get(cid)), key=lambda c: (-counts[c], c))
    queries = [build_query(terms)]
    if named:
        queries.append(build_query(tokens(titles[named[0]])))
    return queries


def _passes(video: Video, filters: Filters) -> bool:
    if filters.max_duration_s is not None and (
            video.duration_s is None or video.duration_s > filters.max_duration_s):
        return False  # unknown duration cannot be shown to satisfy the filter
    if filters.language is not None and video.language != filters.language:
        return False  # unknown language is excluded when a language is requested
    return True


class RecommendationService:
    """FR-03: recommend videos not already in the authorised user's library."""

    def __init__(self, provider, quota):
        self.provider = provider
        self.quota = quota

    def recommend(self, n: int = 10, filters: Filters | None = None) -> list[ScoredVideo]:
        """Return up to ``n`` ranked recommendations with library-based reasons.

        Raises ``AuthRequiredError`` without a read grant and
        ``InsufficientDataError`` when the library has nothing to build a profile from.
        """
        filters = filters or Filters()
        with self.quota.tool_scope():
            search = total_cost(self.quota, {
                "videos.list": CANDIDATE_BATCHES, "search.list": 2,
            })
            self.quota.check(QuotaCost(general=LIBRARY_READ_COST + search.general,
                                       search=search.search))
            status = self.provider.auth_status()
            if status.state != "ok" or not {READ_SCOPE, WRITE_SCOPE} & set(status.scopes):
                raise AuthRequiredError(
                    "Recommendations need read-only access to your YouTube account.")
            library = self.provider.get_library()
            profile = _profile(library)
            if not profile:
                raise InsufficientDataError(
                    "Your library has no liked videos, playlists or subscriptions to learn from.",
                    "Like some videos, subscribe to channels or create a playlist, then retry.",
                )
            in_library = {item.video.video_id for item in (*library.liked, *library.playlist_items)}
            ids = search_candidates(
                lambda q, pages: self.provider.search_videos(
                    q, max_results=SEARCH_RESULTS, pages=pages),
                _queries(library, profile), in_library,
            )
            candidates = self.provider.get_videos(ids) if ids else []
        results = {}
        for video in candidates:
            if (not video.available or video.video_id in in_library
                    or video.video_id in results or not _passes(video, filters)):
                continue
            best = None
            for entry in profile:
                score, detail = score_video(entry.video, video)
                if best is None or score > best[0]:
                    best = (score, entry, detail)
            score, entry, detail = best
            if score:
                reason = f"Similar to {entry.label}: {detail[0].lower()}{detail[1:]}"
            else:
                reason = "Found by searching your library interests; no direct metadata overlap."
            results[video.video_id] = ScoredVideo(video, score, reason)
        return rank(results.values(), lambda s: s.video.video_id)[:n]
