"""FR-04 engagement analysis over the user's library (likes, subscriptions, playlists).

Engagement is counted from library items only, never watch history (BR-02). The
report structure (``EngagementReport``) is shared and must not change without
team agreement; this module only computes it.
"""

from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from youtube_mcp.auth.oauth import READ_SCOPE, WRITE_SCOPE
from youtube_mcp.errors import AuthRequiredError, InsufficientDataError, ValidationError
from youtube_mcp.models import (
    DurationBucket, EngagementReport, Library, Period, PeriodSummary, QuotaCost, RankedEntry,
    SourceCounts, TrendPoint, Video,
)
from youtube_mcp.providers.base import LIBRARY_READ_COST

__all__ = ["AnalysisService", "LONG_MIN_S", "MEDIUM_MIN_S", "TOP_N", "build_report"]

# Duration buckets (the same boundaries YouTube search uses for videoDuration):
# short < 4 min, medium 4-20 min, long > 20 min; unknown when duration is missing.
MEDIUM_MIN_S = 4 * 60
LONG_MIN_S = 20 * 60
TOP_N = 10
CATEGORY_REGION = "US"
SOURCES = ("likes", "subscriptions", "playlist_items")


@dataclass(frozen=True)
class _Item:
    """One library item: a like, a subscription or a playlist entry."""

    source: str  # "likes" | "subscriptions" | "playlist_items"
    key: str  # distinct-item identity: video ID or "sub:<channel ID>"
    channel_id: str | None
    channel_title: str | None
    video: Video | None
    at: datetime | None


def _items(library: Library) -> list[_Item]:
    items = []
    for like in library.liked:
        v = like.video
        items.append(_Item("likes", v.video_id, v.channel_id or None, v.channel_title, v, like.added_at))
    for sub in library.subscriptions:
        items.append(_Item("subscriptions", f"sub:{sub.channel_id}", sub.channel_id,
                           sub.channel_title, None, sub.subscribed_at))
    for entry in library.playlist_items:
        v = entry.video
        items.append(_Item("playlist_items", v.video_id, v.channel_id or None, v.channel_title, v,
                           entry.added_at))
    return items


def _counts(items: Sequence[_Item]) -> SourceCounts:
    c = Counter(item.source for item in items)
    return SourceCounts(c["likes"], c["subscriptions"], c["playlist_items"])


def _ranked(groups: dict[str, list[_Item]], labels: dict[str, str]) -> tuple[RankedEntry, ...]:
    entries = [
        RankedEntry(key, labels.get(key), len({i.key for i in group}), _counts(group))
        for key, group in groups.items()
    ]
    entries.sort(key=lambda e: (-e.distinct_items, e.key))
    return tuple(entries[:TOP_N])


def _bucket(items: Sequence[_Item]) -> DurationBucket:
    videos = {i.key: i.video for i in items if i.video is not None}
    counts = Counter()
    for video in videos.values():
        d = video.duration_s if video.available else None
        counts["unknown" if d is None else "short" if d < MEDIUM_MIN_S
               else "medium" if d <= LONG_MIN_S else "long"] += 1
    return DurationBucket(counts["short"], counts["medium"], counts["long"], counts["unknown"])


def _trend(items: Sequence[_Item]) -> tuple[TrendPoint, ...]:
    months = defaultdict(list)
    for item in items:
        months[item.at.strftime("%Y-%m") if item.at else None].append(item)
    known = sorted(m for m in months if m is not None)
    return tuple(TrendPoint(m, _counts(months[m])) for m in known) + (
        TrendPoint(None, _counts(months.get(None, []))),)


def _summary(items: Sequence[_Item], period: Period | None, categories: dict[str, str]):
    channels, channel_labels, cats = defaultdict(list), {}, defaultdict(list)
    for item in items:
        if item.channel_id:
            channels[item.channel_id].append(item)
            if item.channel_title:
                channel_labels.setdefault(item.channel_id, item.channel_title)
        if item.video is not None and item.video.category_id:
            cats[item.video.category_id].append(item)
    return PeriodSummary(
        period=period,
        totals=_counts(items),
        top_channels=_ranked(channels, channel_labels),
        top_categories=_ranked(cats, categories),
        duration_buckets=_bucket(items),
        trend=_trend(items),
    )


def _in_period(item: _Item, period: Period) -> bool:
    return item.at is not None and period.start <= item.at.date() <= period.end


def _describe(period: Period) -> str:
    return f"{period.start.isoformat()} to {period.end.isoformat()}"


def _compare(a: PeriodSummary, b: PeriodSummary) -> str:
    parts = []
    for name in SOURCES:
        before, after = getattr(a.totals, name), getattr(b.totals, name)
        parts.append(f"{name.replace('_', ' ')} {after - before:+d} ({before} -> {after})")
    text = (f"Period 2 ({_describe(b.period)}) compared with period 1 ({_describe(a.period)}): "
            + ", ".join(parts) + ".")
    top_a = a.top_channels[0] if a.top_channels else None
    top_b = b.top_channels[0] if b.top_channels else None
    if top_a and top_b and top_a.key != top_b.key:
        text += (f" Top channel changed from {top_a.label or top_a.key} "
                 f"to {top_b.label or top_b.key}.")
    elif top_b:
        text += f" Top channel in both periods: {top_b.label or top_b.key}."
    return text


DEFINITION = (
    "Engagement counts distinct items in your YouTube library: liked videos, channel "
    "subscriptions and videos saved to your playlists. Watch history is never used. Channels "
    "and categories are ranked by distinct items, with likes, subscriptions and playlist items "
    "counted separately. Trends use the time a video was liked, added to a playlist or a channel "
    "was subscribed to; items without a reliable time are in the 'unknown' bucket and are left "
    "out of period summaries. Durations: short under 4 minutes, medium 4 to 20 minutes, long over "
    "20 minutes, unknown when not available."
)


def build_report(library: Library, periods: Sequence[Period] = (),
                 categories: dict[str, str] | None = None) -> EngagementReport:
    """Compute the engagement report from a library snapshot (pure, deterministic)."""
    if len(periods) > 2:
        raise ValidationError("Provide at most 2 periods.")
    if any(p.start > p.end for p in periods):
        raise ValidationError("A period's start must be on or before its end.")
    items = _items(library)
    categories = categories or {}
    summaries = tuple(
        _summary([i for i in items if _in_period(i, p)], p, categories) for p in periods)
    truncated = getattr(library, "truncated", False)
    definition = DEFINITION + (" Some sources stopped at their read limit, so counts are a "
                               "lower bound." if truncated else "")
    return EngagementReport(
        overall=_summary(items, None, categories),
        periods=summaries,
        comparison=_compare(*summaries) if len(summaries) == 2 else None,
        definition=definition,
    )


class AnalysisService:
    """FR-04: engagement analysis for the authorised user."""

    def __init__(self, provider, quota):
        self.provider = provider
        self.quota = quota

    def analyse(self, periods: Sequence[Period] = ()) -> EngagementReport:
        """Return the engagement report, optionally with one or two periods compared."""
        if len(periods) > 2 or any(p.start > p.end for p in periods):
            raise ValidationError("Provide at most 2 periods, each with start on or before end.")
        with self.quota.tool_scope():
            self.quota.check(QuotaCost(general=LIBRARY_READ_COST
                                       + self.quota.cost_of("videoCategories.list").general))
            status = self.provider.auth_status()
            if status.state != "ok" or not {READ_SCOPE, WRITE_SCOPE} & set(status.scopes):
                raise AuthRequiredError("Engagement analysis needs read-only access to your account.")
            library = self.provider.get_library()
            if not (library.liked or library.subscriptions or library.playlist_items):
                raise InsufficientDataError(
                    "Your library has no liked videos, subscriptions or playlist items to analyse.",
                    "Like some videos, subscribe to channels or create a playlist, then retry.",
                )
            categories = self.provider.get_categories(CATEGORY_REGION)
        return build_report(library, periods, categories)

