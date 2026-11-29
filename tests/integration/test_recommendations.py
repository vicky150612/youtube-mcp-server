"""Issue #11: FR-03 recommendations with the fixture provider."""

import pytest

from youtube_mcp.errors import AuthRequiredError, InsufficientDataError, OverBudgetError
from youtube_mcp.models import Filters
from youtube_mcp.providers.base import LIBRARY_READ_COST
from youtube_mcp.providers.fixture import FixtureProvider
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.services.recommendation import RecommendationService

LIBRARY_IDS = {f"Fixture000{i}" for i in (1, 2, 3, 5, 6, 7, 8)}
ALLOWED = {"auth_status", "get_library", "search_videos", "get_videos"}
UC3 = "UC" + "0" * 21 + "3"


def service(provider, **limits):
    return RecommendationService(provider, QuotaManager(QuotaLedger(), **limits))


def test_recommends_videos_outside_the_library_with_reasons(fixture_provider):
    results = service(fixture_provider).recommend()
    ids = [r.video.video_id for r in results]
    assert ids and not set(ids) & LIBRARY_IDS
    assert "Fixture0004" not in ids  # unavailable
    assert len(ids) == len(set(ids))
    assert all(r.reason.startswith(("Similar to ", "Found by")) for r in results)
    assert any("liked video" in r.reason or "playlist" in r.reason for r in results)
    assert [(-r.score, r.video.video_id) for r in results] == sorted(
        (-r.score, r.video.video_id) for r in results)


def test_uses_only_library_reads_never_watch_history(fixture_provider):
    service(fixture_provider).recommend()
    assert {c[0] for c in fixture_provider.calls} <= ALLOWED
    assert sum(c[3] for c in fixture_provider.calls if c[0] == "search_videos") <= 2


def test_n_limits_results(fixture_provider):
    assert len(service(fixture_provider).recommend(n=1)) == 1


def test_language_filter_excludes_other_and_unknown_languages(fixture_provider):
    results = service(fixture_provider).recommend(filters=Filters(language="es"))
    assert [r.video.video_id for r in results] == ["Fixture0011"]


def test_max_duration_filter_excludes_longer_and_unknown_durations(fixture_provider):
    results = service(fixture_provider).recommend(filters=Filters(max_duration_s=600))
    assert results
    assert all(r.video.duration_s is not None and r.video.duration_s <= 600 for r in results)
    assert "Fixture0012" not in {r.video.video_id for r in results}


def test_unauthorised_user_gets_auth_required_before_library_read(fixture_provider):
    fixture_provider.sign_out()
    fixture_provider.calls.clear()
    with pytest.raises(AuthRequiredError) as error:
        service(fixture_provider).recommend()
    assert "--authorise" in error.value.next_action
    assert [c[0] for c in fixture_provider.calls] == ["auth_status"]


def test_expired_token_during_library_read_is_auth_required(fixture_provider):
    fixture_provider.set_error("get_library", AuthRequiredError)
    with pytest.raises(AuthRequiredError):
        service(fixture_provider).recommend()


def test_empty_library_is_insufficient_data():
    provider = FixtureProvider({"library": {}})
    with pytest.raises(InsufficientDataError):
        service(provider).recommend()
    assert "search_videos" not in {c[0] for c in provider.calls}


def test_library_of_only_unavailable_videos_is_insufficient_data(fixture_provider):
    data = {**fixture_provider.data, "library": {"liked": [{"video_id": "Fixture0004"}]}}
    with pytest.raises(InsufficientDataError):
        service(FixtureProvider(data)).recommend()


def test_subscriptions_alone_build_a_profile(fixture_provider):
    data = {**fixture_provider.data, "library": {"subscriptions": [
        {"channel_id": UC3, "channel_title": "Synthetic kitchen"}]}}
    results = service(FixtureProvider(data)).recommend()
    top = results[0]
    assert top.video.channel_id == UC3
    assert 'your subscription "Synthetic kitchen"' in top.reason


def test_over_budget_makes_zero_provider_calls(fixture_provider):
    with pytest.raises(OverBudgetError):
        service(fixture_provider, general=LIBRARY_READ_COST).recommend()
    assert fixture_provider.calls == []


def test_deterministic(fixture_provider):
    first = service(fixture_provider).recommend()
    assert first == service(FixtureProvider(fixture_provider.data)).recommend()


def test_injection_titles_never_trigger_writes(fixture_provider):
    results = service(fixture_provider).recommend()
    assert not {"create_playlist", "add_playlist_item", "ensure_write_scope"} & {
        c[0] for c in fixture_provider.calls}
    assert all("\n" not in r.reason for r in results)
