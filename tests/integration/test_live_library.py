import httpx
import pytest

from youtube_mcp.errors import AuthRequiredError
from youtube_mcp.providers.live import LiveProvider
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager


class OAuth:
    def token(self, *, write=False):
        return "fixture-write" if write else "fixture-read"

    def ensure_write_scope(self):
        pass


def test_likes_fallback_unknown_time_and_unavailable_video():
    def response(request):
        assert request.headers["Authorization"] == "Bearer fixture-read"
        resource = request.url.path.rsplit("/", 1)[-1]
        params = request.url.params
        if resource == "channels":
            return httpx.Response(200, json={"items": [{"id": "FixtureChannel"}]})
        if resource == "videos" and params.get("myRating") == "like":
            return httpx.Response(200, json={"items": [{"id": "Fixture0001"}]})
        if resource == "videos":
            assert params["id"] == "Fixture0001"
        return httpx.Response(200, json={"items": []})

    quota = QuotaManager(QuotaLedger())
    provider = LiveProvider(quota, oauth=OAuth(),
                            http=httpx.Client(transport=httpx.MockTransport(response)))
    library = provider.get_library()
    assert library.liked[0].added_at is None
    assert library.liked[0].video.video_id == "Fixture0001"
    assert library.liked[0].video.available is False
    assert quota.status().general_remaining == 9995


def test_read_and_write_grants_must_select_same_channel():
    def response(request):
        assert request.method == "GET"
        return httpx.Response(200, json={"items": [{"id": request.headers["Authorization"]}]})

    quota = QuotaManager(QuotaLedger())
    provider = LiveProvider(quota, oauth=OAuth(),
                            http=httpx.Client(transport=httpx.MockTransport(response)))
    with pytest.raises(AuthRequiredError):
        provider.ensure_write_scope()
    with pytest.raises(AuthRequiredError):
        provider.create_playlist("Synthetic")
    assert quota.status().general_remaining == 9998


def test_verified_writes_are_private_and_accounted_for():
    import json

    writes = []

    def response(request):
        if request.method == "GET":
            return httpx.Response(200, json={"items": [{"id": "FixtureChannel"}]})
        assert request.headers["Authorization"] == "Bearer fixture-write"
        writes.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "PLfixture"})

    quota = QuotaManager(QuotaLedger())
    provider = LiveProvider(quota, oauth=OAuth(),
                            http=httpx.Client(transport=httpx.MockTransport(response)))
    with quota.tool_scope():
        provider.ensure_write_scope()
        playlist_id = provider.create_playlist("Synthetic")
        provider.add_playlist_item(playlist_id, "Fixture0001")
    assert writes[0]["status"]["privacyStatus"] == "private"
    assert writes[1]["snippet"]["resourceId"]["videoId"] == "Fixture0001"
    assert quota.status().general_remaining == 9898


def test_large_library_stops_at_read_limits_and_sets_truncated():
    """Plan Section 2 "Library read limits": every source is capped, cost <= 58 units."""
    from youtube_mcp.providers.base import LIBRARY_READ_COST

    requests = []

    def page(items):
        return httpx.Response(200, json={"items": items, "nextPageToken": f"t{len(requests)}"})

    def response(request):
        requests.append(request)
        resource = request.url.path.rsplit("/", 1)[-1]
        params = request.url.params
        if resource == "channels":
            return httpx.Response(200, json={"items": [{
                "id": "FixtureChannel",
                "contentDetails": {"relatedPlaylists": {"likes": "LLfixture"}}}]})
        if resource == "playlistItems":
            n = int(params["maxResults"])
            return page([{"snippet": {"resourceId": {"videoId": f"V{len(requests):05d}xxxxx"[:11]},
                                      "publishedAt": "2026-11-01T00:00:00Z"}}] * n)
        if resource == "subscriptions":
            return page([{"snippet": {"resourceId": {"channelId": "UCfixture"},
                                      "title": "Synthetic", "publishedAt": None}}] * 50)
        if resource == "playlists":
            n = int(params["maxResults"])
            return page([{"id": f"PL{i}", "snippet": {"title": "Synthetic"},
                          "contentDetails": {"itemCount": 999}} for i in range(n)])
        return httpx.Response(200, json={"items": []})

    quota = QuotaManager(QuotaLedger())
    provider = LiveProvider(quota, oauth=OAuth(),
                            http=httpx.Client(transport=httpx.MockTransport(response)))
    library = provider.get_library()

    assert library.truncated is True
    assert len(library.liked) == 200
    assert len(library.subscriptions) == 200
    assert len(library.playlists) == 20
    assert len(library.playlist_items) == 20 * 50
    used = 10_000 - quota.status().general_remaining
    assert used == len(requests) <= LIBRARY_READ_COST


def test_small_library_is_not_truncated():
    def response(request):
        resource = request.url.path.rsplit("/", 1)[-1]
        if resource == "channels":
            return httpx.Response(200, json={"items": [{"id": "FixtureChannel"}]})
        return httpx.Response(200, json={"items": []})

    provider = LiveProvider(QuotaManager(QuotaLedger()), oauth=OAuth(),
                            http=httpx.Client(transport=httpx.MockTransport(response)))
    assert provider.get_library().truncated is False


def test_library_pre_check_rejects_before_any_request():
    from youtube_mcp.errors import OverBudgetError
    from youtube_mcp.providers.base import LIBRARY_READ_COST

    requests = []
    quota = QuotaManager(QuotaLedger(), general=LIBRARY_READ_COST - 1)
    provider = LiveProvider(quota, oauth=OAuth(), http=httpx.Client(
        transport=httpx.MockTransport(lambda r: requests.append(r) or httpx.Response(200))))
    with pytest.raises(OverBudgetError):
        provider.get_library()
    assert requests == []
