"""Issue #16: LiveProvider response mapping and error mapping (synthetic responses only)."""

from pathlib import Path

import httpx
import pytest

from youtube_mcp.errors import (
    AuthRequiredError, ChannelRequiredError, ForbiddenError, NotFoundError, ProviderError,
    QuotaExceededError, RateLimitedError,
)
from youtube_mcp.providers import live as live_module
from youtube_mcp.providers.live import LiveProvider, _channel, _error, _video
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager

UC = "UC" + "0" * 22


def make(handler, **limits):
    quota = QuotaManager(QuotaLedger(), **limits)
    client = httpx.Client(transport=httpx.MockTransport(handler))
    return LiveProvider(quota, api_key="synthetic-key", http=client, wait=lambda _: None), quota


def video_row(**snippet):
    return {"id": "Fixture0001", "snippet": {"title": "Synthetic", "channelId": UC, **snippet}}


@pytest.mark.parametrize("snippet, expected", [
    ({"defaultAudioLanguage": "en-GB", "defaultLanguage": "fr"}, "en"),
    ({"defaultLanguage": "PT-br"}, "pt"),
    ({"defaultAudioLanguage": "es"}, "es"),
    ({}, None),
])
def test_language_prefers_audio_then_default_primary_subtag(snippet, expected):
    assert _video(video_row(**snippet)).language == expected


def test_video_mapping_full_and_minimal():
    full = _video({**video_row(
        description="Synthetic text", tags=["a", "b"], channelTitle="Synthetic channel",
        categoryId="27", publishedAt="2026-01-02T03:04:05Z",
    ), "contentDetails": {"duration": "PT1H1S"}})
    assert (full.description, full.tags, full.category_id, full.duration_s) == (
        "Synthetic text", ("a", "b"), "27", 3601)
    assert full.published_at.isoformat() == "2026-01-02T03:04:05+00:00"
    minimal = _video(video_row())
    assert minimal.tags == () and minimal.description is None
    assert minimal.duration_s is None and minimal.published_at is None
    assert _video({**video_row(), "contentDetails": {"duration": "P1Y"}}).duration_s is None


def test_channel_mapping_handle_and_keywords():
    row = {"id": UC, "snippet": {"title": "Synthetic", "customUrl": "@synthetic"},
           "brandingSettings": {"channel": {"keywords": 'unbalanced "quote'}},
           "contentDetails": {"relatedPlaylists": {"uploads": "UU" + "0" * 22}}}
    channel = _channel(row)
    assert channel.handle == "@synthetic"
    assert channel.keywords == ("unbalanced", '"quote')  # shlex failure falls back to split
    assert channel.uploads_playlist_id == "UU" + "0" * 22
    assert channel.subscriber_count is None and channel.video_count is None
    assert _channel({"id": UC, "snippet": {"title": "x", "customUrl": "legacyname"}}).handle is None


@pytest.mark.parametrize("status, reason, expected", [
    (403, "quotaExceeded", QuotaExceededError),
    (403, "dailyLimitExceeded", QuotaExceededError),
    (429, None, RateLimitedError),
    (403, "userRateLimitExceeded", RateLimitedError),
    (403, "youtubeSignupRequired", ChannelRequiredError),
    (400, "invalid_grant", AuthRequiredError),
    (401, None, AuthRequiredError),
    (403, "insufficientPermissions", AuthRequiredError),
    (404, "videoNotFound", NotFoundError),
    (404, None, NotFoundError),
    (403, "forbidden", ForbiddenError),
    (500, "backendError", ProviderError),
    (400, "badRequest", ProviderError),
])
def test_error_mapping_table(status, reason, expected):
    assert type(_error(status, reason)) is expected


def test_only_live_provider_calls_the_youtube_api():
    package = Path(live_module.__file__).parents[1]
    callers = {
        path.relative_to(package).as_posix()
        for path in package.rglob("*.py")
        if "googleapis.com/youtube" in path.read_text(encoding="utf-8")
    }
    assert callers == {"providers/live.py"}
    assert live_module.API == "https://www.googleapis.com/youtube/v3/"


def test_requests_only_needed_parts_and_fields_and_uses_header_key():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"items": [{"id": UC, "snippet": {"title": "S"}}]})

    provider, _ = make(handler)
    provider.get_channels([UC])
    params = seen[0].url.params
    assert params["part"] == "snippet,statistics,topicDetails,contentDetails,brandingSettings"
    assert params["fields"].startswith("nextPageToken,items(")
    assert "key" not in params and seen[0].headers["X-Goog-Api-Key"] == "synthetic-key"


def test_private_and_missing_videos_are_omitted_from_public_reads():
    def handler(_):
        return httpx.Response(200, json={"items": [
            {**video_row(), "status": {"privacyStatus": "public"}},
            {**video_row(), "id": "Fixture0002", "status": {"privacyStatus": "private"}},
        ]})

    provider, _ = make(handler)
    videos = provider.get_videos(["Fixture0001", "Fixture0002", "Fixture0003"])
    assert [v.video_id for v in videos] == ["Fixture0001"]


def test_duplicate_ids_are_requested_once_and_empty_input_makes_no_call():
    calls = []

    def handler(request):
        calls.append(request.url.params["id"])
        return httpx.Response(200, json={"items": [video_row()]})

    provider, quota = make(handler)
    assert provider.get_videos([]) == []
    provider.get_videos(["Fixture0001", "Fixture0001"])
    assert calls == ["Fixture0001"]
    assert quota.status().general_remaining == 9_999


def test_rate_limit_retries_once_then_raises():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(429, json={"error": {"errors": [{"reason": "rateLimitExceeded"}]}})

    provider, _ = make(handler)
    with pytest.raises(RateLimitedError):
        provider.get_videos(["Fixture0001"])
    assert len(calls) == 2


def test_rate_limit_retry_then_success():
    responses = iter([
        httpx.Response(429, json={}),
        httpx.Response(200, json={"items": [video_row()]}),
    ])
    provider, quota = make(lambda _: next(responses))
    assert provider.get_videos(["Fixture0001"])[0].video_id == "Fixture0001"
    assert quota.status().general_remaining == 9_998  # both attempts reserved


def test_quota_exceeded_exhausts_bucket_and_reports_reset():
    provider, quota = make(lambda _: httpx.Response(
        403, json={"error": {"errors": [{"reason": "quotaExceeded"}]}}))
    with pytest.raises(QuotaExceededError) as error:
        provider.get_videos(["Fixture0001"])
    assert "Next reset at" in error.value.message
    assert quota.status().general_remaining == 0


@pytest.mark.parametrize("response", [
    httpx.Response(200, text="not json"),
    httpx.Response(200, json=["list"]),
    httpx.Response(200, json={}),
    httpx.Response(502, text="<html>upstream detail</html>"),
])
def test_malformed_responses_become_provider_error(response):
    provider, _ = make(lambda _: response)
    with pytest.raises(ProviderError) as error:
        provider.get_videos(["Fixture0001"])
    assert "upstream" not in error.value.message


def test_network_failure_is_safe_provider_error():
    def handler(request):
        raise httpx.ConnectError("synthetic-key leaked in transport detail", request=request)

    provider, _ = make(handler)
    with pytest.raises(ProviderError) as error:
        provider.get_videos(["Fixture0001"])
    assert "synthetic-key" not in error.value.message
    assert error.value.__cause__ is None
