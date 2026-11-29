"""Issue #13: playlist selection rules (unit level)."""

import pytest

from youtube_mcp.models import PlaylistConstraints, Video
from youtube_mcp.services.playlist import PlaylistService, format_duration
from youtube_mcp.errors import ConstraintError

UC1 = "UC" + "0" * 21 + "1"


def v(vid, duration, language="en", **kw):
    return Video(vid, kw.pop("title", "Synthetic rust"), UC1, duration_s=duration,
                 language=language, **kw)


@pytest.mark.parametrize("seconds, text", [(59, "0:59"), (600, "10:00"), (3730, "1:02:10")])
def test_format_duration(seconds, text):
    assert format_duration(seconds) == text


@pytest.mark.parametrize("video, allowed", [
    (v("A", 100), True),
    (v("B", 301), False),            # longer than max
    (v("C", None), False),           # unknown duration
    (v("D", 0), False),
    (v("E", 100, available=False), False),
    (v("F", 100, language="es"), False),
    (v("G", 100, language=None), False),
])
def test_eligibility(video, allowed):
    c = PlaylistConstraints("rust", 600, 300, language="en")
    assert PlaylistService._eligible(c, video) is allowed


def test_language_none_accepts_any_known_language():
    c = PlaylistConstraints("rust", 600, 300)
    assert PlaylistService._eligible(c, v("A", 100, language="es"))
    assert not PlaylistService._eligible(c, v("B", 100, language=None))


def test_greedy_selection_stays_within_upper_tolerance():
    svc = PlaylistService(None, None)
    c = PlaylistConstraints("rust", 600, 600)
    selected, _ = svc._select(c, [v("Big0000000A", 500), v("Big0000000B", 500),
                                  v("Small00000C", 100)])
    total = sum(x.duration_s for x in selected)
    assert 540 <= total <= 660


def test_selection_below_lower_tolerance_is_constraint_error():
    svc = PlaylistService(None, None)
    with pytest.raises(ConstraintError):
        svc._select(PlaylistConstraints("rust", 600, 300), [v("Short000001", 200)])
