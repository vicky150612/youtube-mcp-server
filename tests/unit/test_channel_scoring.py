"""Issue #10: shared channel scoring (services/similarity.py)."""

import pytest

from youtube_mcp.models import Channel, Video
from youtube_mcp.services.similarity import CHANNEL_WEIGHTS, score_channel

UC1, UC2 = "UC" + "0" * 21 + "1", "UC" + "0" * 21 + "2"


def channel(cid=UC1, title="Synthetic data school", **kw):
    return Channel(cid, title, **kw)


def test_weights_match_srs():
    assert CHANNEL_WEIGHTS == {"title": 0.2, "description": 0.35, "keywords": 0.25,
                               "topics": 0.15, "recent_uploads": 0.05}
    assert sum(CHANNEL_WEIGHTS.values()) == pytest.approx(1.0)


def test_identical_profiles_score_one():
    uploads = (Video("Fixture0001", "SQL joins", UC1, tags=("sql",)),)
    kw = dict(description="Databases explained", keywords=("sql",),
              topics=("https://en.wikipedia.org/wiki/Computer_science",), recent_uploads=uploads)
    score, reason = score_channel(channel(**kw), channel(UC2, **kw))
    assert score == 1.0
    assert reason.startswith("Shared description words:")


def test_missing_features_renormalised():
    # Only title (0.2) and keywords (0.25) are comparable on both sides.
    source = channel(keywords=("sql", "databases"), description="text")
    candidate = channel(UC2, title="Other name", keywords=("sql", "cooking"))
    score, reason = score_channel(source, candidate)
    assert score == round((0.25 * (1 / 3)) / 0.45, 4)
    assert reason == "Shared keywords: sql."


def test_topic_urls_are_reduced_to_topic_names():
    source = channel(title="a", topics=("https://en.wikipedia.org/wiki/Video_game_culture",))
    candidate = channel(UC2, title="b", topics=("https://en.wikipedia.org/wiki/Video_game",))
    score, reason = score_channel(source, candidate)
    assert "game" in reason and "video" in reason
    assert score == round(0.15 * (2 / 3) / 0.35, 4)


def test_recent_uploads_contribute():
    up = (Video("Fixture0001", "Rust ownership", UC1),)
    source = channel(title="x", recent_uploads=up)
    candidate = channel(UC2, title="y", recent_uploads=(Video("Fixture0002", "Rust traits", UC2),))
    assert score_channel(source, candidate)[1] == "Shared words in recent uploads: rust."


def test_no_comparable_metadata():
    assert score_channel(channel(title="!!"), channel(UC2, title="??")) == (
        0.0, "No comparable metadata.")


def test_deterministic():
    a = channel(description="one two three", keywords=("x", "y"))
    b = channel(UC2, description="two three four", keywords=("y",))
    assert score_channel(a, b) == score_channel(a, b)
