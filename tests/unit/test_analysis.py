"""Issue #12: engagement calculations (pure build_report)."""

from datetime import UTC, date, datetime

from youtube_mcp.models import (
    DurationBucket, Library, LikedVideo, Period, PlaylistItem, SourceCounts, Subscription, Video,
)
from youtube_mcp.services.analysis import LONG_MIN_S, MEDIUM_MIN_S, build_report

UC1 = "UC" + "0" * 21 + "1"


def v(vid, duration=None, **kw):
    return Video(vid, "Synthetic", kw.pop("channel_id", UC1), duration_s=duration, **kw)


def at(day):
    return datetime(2026, 1, day, 12, tzinfo=UTC)


def test_bucket_boundaries():
    videos = [v("A", MEDIUM_MIN_S - 1), v("B", MEDIUM_MIN_S), v("C", LONG_MIN_S),
              v("D", LONG_MIN_S + 1), v("E"), v("F", 30, available=False)]
    library = Library(tuple(LikedVideo(x, None) for x in videos), (), (), ())
    assert build_report(library).overall.duration_buckets == DurationBucket(1, 2, 1, 2)


def test_distinct_items_count_a_video_once_but_sources_separately():
    video = v("A", 60, category_id="27")
    library = Library((LikedVideo(video, at(1)),), (Subscription(UC1, "Synthetic", at(2)),), (),
                      (PlaylistItem("PL1", video, at(3)), PlaylistItem("PL2", video, at(4))))
    overall = build_report(library).overall
    channel = overall.top_channels[0]
    assert channel.distinct_items == 2  # video A + the subscription
    assert channel.sources == SourceCounts(1, 1, 2)
    assert overall.top_categories[0].distinct_items == 1
    assert overall.duration_buckets == DurationBucket(1, 0, 0, 0)


def test_period_bounds_are_inclusive():
    library = Library(tuple(LikedVideo(v(f"V{d}"), at(d)) for d in (1, 2, 3)), (), (), ())
    report = build_report(library, [Period(date(2026, 1, 1), date(2026, 1, 2))])
    assert report.periods[0].totals.likes == 2


def test_unknown_trend_bucket_always_present():
    assert build_report(Library((), (), (), ())).overall.trend[-1].month is None


def test_unavailable_videos_have_no_channel_rank():
    library = Library((LikedVideo(Video("X", "Unavailable video", "", available=False), None),),
                      (), (), ())
    overall = build_report(library).overall
    assert overall.top_channels == () and overall.totals.likes == 1


def test_ranking_ties_break_by_key():
    other = "UC" + "0" * 21 + "2"
    library = Library((LikedVideo(v("B", channel_id=other), None), LikedVideo(v("A"), None)),
                      (), (), ())
    assert [e.key for e in build_report(library).overall.top_channels] == [UC1, other]
