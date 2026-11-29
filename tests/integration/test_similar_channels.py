"""Issue #10: FR-02 similar channels with the fixture provider."""

import pytest

from youtube_mcp.errors import InsufficientDataError, NotFoundError, OverBudgetError
from youtube_mcp.providers.fixture import FixtureProvider
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.services.similarity import SimilarityService

UC1, UC2, UC3 = (f"UC{'0' * 21}{i}" for i in (1, 2, 3))


def service(provider, **limits):
    return SimilarityService(provider, QuotaManager(QuotaLedger(), **limits))


def test_similar_channels_by_id_ranked_with_reasons(fixture_provider):
    results = service(fixture_provider).similar_channels(UC1)
    ids = [r.channel.channel_id for r in results]
    assert set(ids) == {UC2, UC3} and UC1 not in ids
    assert all(r.reason for r in results)
    assert [(-r.score, r.channel.channel_id) for r in results] == sorted(
        (-r.score, r.channel.channel_id) for r in results)
    assert all(r.channel.recent_uploads is not None for r in results)
    searches = [c for c in fixture_provider.calls if c[0] == "search_channels"]
    assert 1 <= len(searches) <= 2


def test_handle_is_resolved_through_provider(fixture_provider):
    by_handle = service(fixture_provider).similar_channels("@fixtureclass")
    assert ("resolve_channel", "@fixtureclass") in fixture_provider.calls
    assert by_handle == service(FixtureProvider(fixture_provider.data)).similar_channels(UC1)


def test_uc_id_skips_resolution(fixture_provider):
    service(fixture_provider).similar_channels(UC1)
    assert "resolve_channel" not in {c[0] for c in fixture_provider.calls}


def test_n_limits_results(fixture_provider):
    assert len(service(fixture_provider).similar_channels(UC1, n=1)) == 1


def test_source_profile_uses_recent_uploads(fixture_provider):
    service(fixture_provider).similar_channels(UC1)
    assert ("get_recent_uploads", UC1, 10) in fixture_provider.calls


@pytest.mark.parametrize("ref", ["@nobody", "UC" + "9" * 22])
def test_unknown_channel_is_not_found(fixture_provider, ref):
    with pytest.raises(NotFoundError):
        service(fixture_provider).similar_channels(ref)
    assert "search_channels" not in {c[0] for c in fixture_provider.calls}


def test_title_only_channel_is_insufficient_data():
    provider = FixtureProvider({"channels": [{"channel_id": UC1, "title": "Synthetic bare"}]})
    with pytest.raises(InsufficientDataError):
        service(provider).similar_channels(UC1)
    assert "search_channels" not in {c[0] for c in provider.calls}


def test_hidden_subscriber_count_channel_still_scored(fixture_provider):
    results = service(fixture_provider).similar_channels(UC2)
    assert results and {r.channel.channel_id for r in results} <= {UC1, UC3}


def test_over_budget_makes_zero_provider_calls(fixture_provider):
    with pytest.raises(OverBudgetError):
        service(fixture_provider, general=10).similar_channels(UC1)
    assert fixture_provider.calls == []


def test_deterministic(fixture_provider):
    first = service(fixture_provider).similar_channels(UC3)
    assert first == service(FixtureProvider(fixture_provider.data)).similar_channels(UC3)
