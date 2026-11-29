"""Issue #6: the package imports and the shared test fixtures work."""

from datetime import UTC, timedelta

import pytest

import youtube_mcp
from youtube_mcp.clock import Clock
from youtube_mcp.providers.base import YouTubeProvider


def test_package_imports():
    assert youtube_mcp.__name__ == "youtube_mcp"


def test_fixture_provider_is_fresh_and_counts_calls(fixture_provider):
    provider: YouTubeProvider = fixture_provider
    assert fixture_provider.calls == []
    videos = provider.get_videos(["Fixture0001"])
    assert [v.video_id for v in videos] == ["Fixture0001"]
    assert fixture_provider.calls


def test_fixtures_dir_contains_provider_data(fixtures_dir):
    assert (fixtures_dir / "provider.json").is_file()


def test_fake_clock_is_utc_and_advances(fake_clock):
    clock: Clock = fake_clock
    start = clock.now()
    assert start.tzinfo is UTC
    assert fake_clock.advance(hours=25) == start + timedelta(hours=25)
    assert fake_clock.advance(timedelta(minutes=5), seconds=1) == start + timedelta(
        hours=25, minutes=5, seconds=1
    )
    assert clock.now() == start + timedelta(hours=25, minutes=5, seconds=1)


def test_tests_are_marked_by_layer(request):
    assert request.node.get_closest_marker("unit") is not None


def test_fake_clock_rejects_naive_time():
    from datetime import datetime

    from conftest import FakeClock

    with pytest.raises(ValueError):
        FakeClock(datetime(2026, 1, 1))
