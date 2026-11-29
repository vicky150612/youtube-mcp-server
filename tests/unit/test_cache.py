"""Issue #19: public metadata cache (cache/store.py, providers/cached.py)."""

from datetime import timedelta

import httpx
import pytest
from conftest import FakeClock

from youtube_mcp.models import Library
from youtube_mcp.providers.cached import CachingProvider
from youtube_mcp.providers.fixture import FixtureProvider
from youtube_mcp.providers.live import LiveProvider
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.cache.store import MAX_TTL, TTLStore

UC1 = "UC" + "0" * 21 + "1"


@pytest.mark.parametrize("ttl", [timedelta(0), timedelta(hours=24, seconds=1), timedelta(-1)])
def test_ttl_must_be_positive_and_at_most_24_hours(ttl):
    with pytest.raises(ValueError):
        TTLStore(ttl=ttl)


def test_default_ttl_is_24_hours():
    assert TTLStore().ttl == MAX_TTL == timedelta(hours=24)


def test_entries_expire_at_ttl(fake_clock):
    store = TTLStore(fake_clock, ttl=timedelta(hours=1))
    store.put("k", "v")
    fake_clock.advance(minutes=59, seconds=59)
    assert store.get("k") == "v"
    fake_clock.advance(seconds=1)
    assert store.get("k") is None
    assert "k" not in store.entries


def test_clock_moving_backwards_invalidates(fake_clock):
    store = TTLStore(fake_clock)
    store.put("k", "v")
    fake_clock.value -= timedelta(seconds=1)
    assert store.get("k") is None


def test_capacity_evicts_least_recently_used(fake_clock):
    store = TTLStore(fake_clock, capacity=2)
    store.put("a", 1)
    store.put("b", 2)
    store.get("a")
    store.put("c", 3)
    assert (store.get("a"), store.get("b"), store.get("c")) == (1, None, 3)


@pytest.fixture
def cached(fixture_provider, fake_clock):
    fixture_provider.ensure_write_scope()
    fixture_provider.calls.clear()
    return CachingProvider(fixture_provider, clock=fake_clock), fixture_provider


@pytest.mark.parametrize("method, args", [
    ("get_videos", (["Fixture0001"],)),
    ("get_channels", ([UC1],)),
    ("get_categories", ("US",)),
    ("get_recent_uploads", (UC1, 5)),
    ("resolve_channel", ("@fixtureclass",)),
])
def test_public_metadata_hits_make_no_provider_call(cached, fake_clock, method, args):
    provider, inner = cached
    first = getattr(provider, method)(*args)
    assert len(inner.calls) == 1
    assert getattr(provider, method)(*args) == first
    assert len(inner.calls) == 1
    fake_clock.advance(hours=24)
    getattr(provider, method)(*args)
    assert len(inner.calls) == 2


def test_partial_hits_fetch_only_missing_ids(cached):
    provider, inner = cached
    provider.get_videos(["Fixture0001"])
    result = provider.get_videos(["Fixture0002", "Fixture0001", "Fixture0002"])
    assert [v.video_id for v in result] == ["Fixture0002", "Fixture0001"]
    assert inner.calls[-1] == ("get_videos", ("Fixture0002",))


def test_unavailable_videos_are_returned_but_not_cached(cached):
    provider, inner = cached
    assert provider.get_videos(["Fixture0004"])[0].available is False
    provider.get_videos(["Fixture0004"])
    assert [c[0] for c in inner.calls] == ["get_videos", "get_videos"]


@pytest.mark.parametrize("method, args", [
    ("search_videos", ("database",)),
    ("search_channels", ("Synthetic",)),
    ("get_library", ()),
    ("account_fingerprint", ()),
    ("auth_status", ()),
    ("ensure_write_scope", ()),
    ("create_playlist", ("Synthetic", "private")),
])
def test_non_public_and_write_operations_are_never_cached(cached, method, args):
    provider, inner = cached
    getattr(provider, method)(*args)
    getattr(provider, method)(*args)
    assert [c[0] for c in inner.calls] == [method, method]


def test_library_snapshots_are_never_stored(cached):
    provider, _ = cached
    provider.get_videos(["Fixture0001"])
    provider.get_library()
    provider.account_fingerprint()
    values = [value for _, value in provider.store.entries.values()]
    assert not any(isinstance(v, Library) for v in values)
    assert {key[0] for key in provider.store.entries} == {"get_videos"}


def test_failed_reads_are_not_cached(fake_clock):
    from youtube_mcp.errors import NotFoundError

    inner = FixtureProvider(errors={"resolve_channel": NotFoundError})
    provider = CachingProvider(inner, clock=fake_clock)
    for _ in range(2):
        with pytest.raises(NotFoundError):
            provider.resolve_channel("@missing")
    assert len(inner.calls) == 2
    assert provider.store.entries == {}


def test_cache_hits_cost_no_quota(fake_clock):
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"items": [{
            "id": "Fixture0001", "snippet": {"title": "Synthetic", "channelId": UC1},
        }]})

    quota = QuotaManager(QuotaLedger(), fake_clock)
    live = LiveProvider(quota, api_key="synthetic", http=httpx.Client(
        transport=httpx.MockTransport(handler)))
    provider = CachingProvider(live, clock=fake_clock)
    provider.get_videos(["Fixture0001"])
    assert quota.status().general_remaining == 9_999
    for _ in range(5):
        assert provider.get_videos(["Fixture0001"])[0].video_id == "Fixture0001"
    assert len(requests) == 1
    assert quota.status().general_remaining == 9_999


def test_cached_values_cannot_be_mutated_by_callers(cached):
    provider, _ = cached
    categories = provider.get_categories("US")
    categories["99"] = "Injected"
    assert "99" not in provider.get_categories("US")
    uploads = provider.get_recent_uploads(UC1)
    uploads.clear()
    assert provider.get_recent_uploads(UC1)


def test_store_is_memory_only():
    store = TTLStore(FakeClock())
    assert not any(hasattr(store, attr) for attr in ("path", "connection", "file"))
