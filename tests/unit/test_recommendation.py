"""Issue #11: recommendation profile, filters and reasons (unit level)."""

from youtube_mcp.models import Filters, Library, LikedVideo, PlaylistItem, Subscription, UserPlaylist
from youtube_mcp.models import Video
from youtube_mcp.services.recommendation import _label, _passes, _profile

UC1 = "UC" + "0" * 21 + "1"


def video(vid, title="Synthetic", **kw):
    return Video(vid, title, UC1, **kw)


def test_profile_uses_likes_playlists_and_subscriptions_only_once():
    library = Library(
        liked=(LikedVideo(video("Fixture0001", "Liked one"), None),
               LikedVideo(video("Fixture0002", available=False), None)),
        subscriptions=(Subscription(UC1, "Synthetic channel", None),),
        playlists=(UserPlaylist("PL1", "Study", 2),),
        playlist_items=(PlaylistItem("PL1", video("Fixture0001", "Liked one"), None),
                        PlaylistItem("PL1", video("Fixture0003", "Saved"), None)),
    )
    labels = [entry.label for entry in _profile(library)]
    assert labels == [
        'liked video "Liked one"',
        'video "Saved" in your playlist "Study"',
        'your subscription "Synthetic channel"',
    ]


def test_labels_strip_control_characters_and_truncate():
    assert _label("Bad\ntitle\x00now") == "Bad title now"
    long = _label("x" * 100)
    assert len(long) == 60 and long.endswith("…")


def test_filters():
    short_en = video("Fixture0001", duration_s=300, language="en")
    unknown = video("Fixture0002")
    assert _passes(short_en, Filters())
    assert _passes(short_en, Filters(max_duration_s=300, language="en"))
    assert not _passes(short_en, Filters(max_duration_s=299))
    assert not _passes(short_en, Filters(language="es"))
    assert _passes(unknown, Filters())
    assert not _passes(unknown, Filters(max_duration_s=600))
    assert not _passes(unknown, Filters(language="en"))
