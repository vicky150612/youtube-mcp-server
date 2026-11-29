"""Issue #9: FR-01 similar videos with the fixture provider."""

import pytest

from youtube_mcp.errors import OverBudgetError, UnavailableError
from youtube_mcp.providers.fixture import FixtureProvider
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.services.similarity import SimilarityService

UC1, UC2 = "UC" + "0" * 21 + "1", "UC" + "0" * 21 + "2"


def service(provider, **limits):
    return SimilarityService(provider, QuotaManager(QuotaLedger(), **limits))


def search_pages(provider):
    return sum(call[3] for call in provider.calls if call[0] == "search_videos")


def test_similar_videos_ranked_with_reasons(fixture_provider):
    results = service(fixture_provider).similar_videos("Fixture0001")
    ids = [r.video.video_id for r in results]
    assert ids[0] == "Fixture0002"  # same channel, category and overlapping tags
    assert "Fixture0001" not in ids  # source excluded
    assert "Fixture0004" not in ids  # unavailable excluded
    assert len(ids) == len(set(ids))
    assert all(r.reason for r in results)
    assert [(-r.score, r.video.video_id) for r in results] == sorted(
        (-r.score, r.video.video_id) for r in results)
    assert search_pages(fixture_provider) <= 2


def test_results_are_deterministic(fixture_provider, fixtures_dir):
    first = service(fixture_provider).similar_videos("Fixture0001")
    again = service(FixtureProvider.from_json(fixtures_dir / "provider.json")).similar_videos(
        "Fixture0001")
    assert first == again


def test_n_limits_results(fixture_provider):
    assert len(service(fixture_provider).similar_videos("Fixture0001", n=2)) == 2


def test_source_without_tags_or_description_still_returns_results(fixture_provider):
    results = service(fixture_provider).similar_videos("Fixture0003")
    assert results and all(0 <= r.score <= 1 for r in results)


@pytest.mark.parametrize("video_id", ["Fixture0004", "Fixture9999"])
def test_private_or_missing_source_is_unavailable(fixture_provider, video_id):
    with pytest.raises(UnavailableError):
        service(fixture_provider).similar_videos(video_id)
    assert [c[0] for c in fixture_provider.calls] == ["get_videos"]


def test_over_budget_makes_zero_provider_calls(fixture_provider):
    with pytest.raises(OverBudgetError):
        service(fixture_provider, search=1).similar_videos("Fixture0001")
    assert fixture_provider.calls == []


def test_injection_style_metadata_never_triggers_writes(fixture_provider):
    service(fixture_provider).similar_videos("Fixture0007")
    assert not {"create_playlist", "add_playlist_item", "ensure_write_scope"} & {
        c[0] for c in fixture_provider.calls}


def test_duplicates_and_reuploads_are_excluded():
    data = {"videos": [
        {"video_id": "Source00001", "title": "Synthetic rust basics", "channel_id": UC1},
        {"video_id": "Reupload001", "title": "Synthetic Rust Basics", "channel_id": UC1},
        {"video_id": "Reupload002", "title": "synthetic rust basics!", "channel_id": UC2},
        {"video_id": "Repeat00001", "title": "Synthetic rust advanced", "channel_id": UC2},
        {"video_id": "Repeat00002", "title": "Synthetic rust advanced", "channel_id": UC2},
    ], "search_videos": {
        "synthetic rust basics": ["Source00001", "Reupload001", "Reupload002", "Repeat00001",
                                  "Repeat00001", "Repeat00002"],
    }}
    results = service(FixtureProvider(data)).similar_videos("Source00001")
    ids = [r.video.video_id for r in results]
    assert "Source00001" not in ids and "Reupload001" not in ids  # source re-upload, same channel
    assert ids.count("Repeat00001") == 1
    assert ("Repeat00001" in ids) != ("Repeat00002" in ids)  # same title + channel kept once
    assert "Reupload002" in ids  # same title on another channel is a distinct video


def test_no_candidates_returns_empty_list():
    data = {"videos": [{"video_id": "Lonely00001", "title": "Zzqx", "channel_id": UC1}]}
    provider = FixtureProvider(data)
    assert service(provider).similar_videos("Lonely00001") == []
