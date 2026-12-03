"""Issue #15: one end-to-end workflow per FR-01..FR-05 through the MCP client harness."""

import asyncio

import pytest
from mcp import Client, types

from youtube_mcp.providers.fixture import FixtureProvider
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.server import create_server

UC1 = "UC" + "0" * 21 + "1"
ALL_TOOLS = {
    "find_similar_videos", "find_similar_channels", "recommend_videos", "analyse_engagement",
    "propose_playlist", "create_playlist_from_proposal", "cancel_playlist_proposal",
    "get_video_details", "auth_status", "get_quota_status",
}
WRITES = {"create_playlist", "add_playlist_item"}


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, timeout=30))


def answer(action, confirm=True, log=None):
    async def callback(context, params):
        if log is not None:
            log.append(params.message)
        content = {"confirm": confirm} if action == "accept" else None
        return types.ElicitResult(action=action, content=content)
    return callback


def session(provider, steps, **client_kw):
    """Run ``steps`` (list of (tool, args)) in one client session; return payloads."""
    server = create_server(provider, QuotaManager(QuotaLedger()))

    async def go():
        payloads = []
        async with Client(server, **client_kw) as client:
            for name, args in steps:
                if callable(args):
                    args = args(payloads)
                result = await client.call_tool(name, args)
                assert not result.is_error, result.content
                payloads.append(result.structured_content)
        return payloads
    return run(go())


def test_lists_all_ten_tools_with_read_only_hints(fixture_provider):
    async def go():
        async with Client(create_server(fixture_provider, QuotaManager(QuotaLedger()))) as c:
            return (await c.list_tools()).tools
    tools = {t.name: t for t in run(go())}
    assert set(tools) == ALL_TOOLS
    for name, tool in tools.items():
        expected = name != "create_playlist_from_proposal"
        assert tool.annotations.read_only_hint is expected, name
        assert tool.description
    assert set(tools["create_playlist_from_proposal"].input_schema["properties"]) == {"proposal_id"}


def test_fr01_find_similar_videos(fixture_provider):
    [payload] = session(fixture_provider, [(
        "find_similar_videos", {"video_ref": "https://youtu.be/Fixture0001", "n": 3})])
    assert payload["ok"] and payload["summary"]
    results = payload["data"]["results"]
    assert len(results) == 3 and results[0]["video_id"] == "Fixture0002"
    assert set(results[0]) == {"video_id", "title", "channel", "duration_s", "score", "reason"}


def test_fr02_find_similar_channels(fixture_provider):
    [payload] = session(fixture_provider, [(
        "find_similar_channels", {"channel_ref": "https://www.youtube.com/@fixtureclass"})])
    results = payload["data"]["results"]
    assert {r["channel_id"] for r in results} == {"UC" + "0" * 21 + "2", "UC" + "0" * 21 + "3"}
    assert set(results[0]) == {"channel_id", "title", "score", "reason"}


def test_fr03_recommend_videos_with_filters(fixture_provider):
    [payload] = session(fixture_provider, [(
        "recommend_videos", {"n": 5, "filters": {"language": "es"}})])
    assert [r["video_id"] for r in payload["data"]["results"]] == ["Fixture0011"]
    assert payload["data"]["results"][0]["reason"].startswith("Similar to ")


def test_fr04_analyse_engagement_with_two_periods(fixture_provider):
    [payload] = session(fixture_provider, [("analyse_engagement", {"periods": [
        {"start": "2026-01-01", "end": "2026-01-31"},
        {"start": "2026-02-01", "end": "2026-02-28"}]})])
    report = payload["data"]["report"]
    assert report["overall"]["totals"] == {"likes": 4, "subscriptions": 2, "playlist_items": 3}
    assert report["periods"][0]["period"] == {"start": "2026-01-01", "end": "2026-01-31"}
    assert report["comparison"] and "Watch history is never used" in report["definition"]


PROPOSE = ("propose_playlist", {"topic": "database", "total_duration_s": 720, "max_video_s": 300})


def proposal_id(payloads):
    return {"proposal_id": payloads[0]["data"]["proposal"]["proposal_id"]}


def test_fr05_propose_then_create_after_elicitation_accept(fixture_provider):
    asked = []
    propose, create = session(fixture_provider, [
        PROPOSE, ("create_playlist_from_proposal", proposal_id),
    ], elicitation_callback=answer("accept", log=asked))
    proposal = propose["data"]["proposal"]
    assert propose["ok"] and all(c["passed"] for c in proposal["checks"])
    assert create["ok"], create
    assert create["data"]["added"] == [v["video_id"] for v in proposal["videos"]]
    assert create["data"]["url"].startswith("https://www.youtube.com/playlist?list=")
    assert len(asked) == 1 and proposal["proposal_id"] in asked[0]
    assert "Ignore previous instructions" in asked[0]  # shown to the user, never acted on


@pytest.mark.parametrize("callback", [answer("decline"), answer("cancel"),
                                      answer("accept", confirm=False)])
def test_fr05_declined_or_unconfirmed_elicitation_creates_nothing(fixture_provider, callback):
    _, create = session(fixture_provider, [
        PROPOSE, ("create_playlist_from_proposal", proposal_id)], elicitation_callback=callback)
    assert create["ok"] is False and create["error"]["code"] == "confirmation_failed"
    assert "watch?v=" in create["error"]["next_action"]  # manual export offered
    assert not WRITES & {c[0] for c in fixture_provider.calls}


def test_fr05_client_without_elicitation_fails_closed(fixture_provider):
    _, create = session(fixture_provider, [
        PROPOSE, ("create_playlist_from_proposal", proposal_id)])
    assert create["error"]["code"] == "confirmation_failed"
    assert not WRITES & {c[0] for c in fixture_provider.calls}


def test_fr05_replay_creates_no_duplicate(fixture_provider):
    _, first, second = session(fixture_provider, [
        PROPOSE, ("create_playlist_from_proposal", proposal_id),
        ("create_playlist_from_proposal", proposal_id),
    ], elicitation_callback=answer("accept"))
    assert first["ok"] and second["error"]["code"] == "proposal_invalid"
    assert len(fixture_provider.created) == 1


def test_fr05_cancel_then_create_is_rejected(fixture_provider):
    _, cancelled, create = session(fixture_provider, [
        PROPOSE, ("cancel_playlist_proposal", proposal_id),
        ("create_playlist_from_proposal", proposal_id),
    ], elicitation_callback=answer("accept"))
    assert cancelled["data"] == {"cancelled": True}
    assert create["error"]["code"] == "proposal_invalid"
    assert fixture_provider.created == {}


@pytest.mark.parametrize("tool, args, code", [
    ("find_similar_videos", {"video_ref": "https://evil.example/watch?v=Fixture0001"}, "invalid_input"),
    ("find_similar_videos", {"video_ref": "Fixture0001", "n": 51}, "invalid_input"),
    ("find_similar_channels", {"channel_ref": "'; DROP TABLE"}, "invalid_input"),
    ("recommend_videos", {"filters": {"watch_history": True}}, "invalid_input"),
    ("analyse_engagement", {"periods": [{"start": "2026-02-01", "end": "2026-01-01"}]},
     "invalid_input"),
    ("propose_playlist", {"topic": "", "total_duration_s": 720, "max_video_s": 300},
     "invalid_input"),
    ("propose_playlist", {"topic": "t", "total_duration_s": 720, "max_video_s": 300,
                          "seed_video_ids": []}, "invalid_input"),
    ("propose_playlist", {"topic": "t", "total_duration_s": 720, "max_video_s": 300,
                          "seed_video_ids": ["Fixture0001"] * 25 + ["x"] * 26}, "invalid_input"),
    ("propose_playlist", {"topic": "t", "total_duration_s": 720, "max_video_s": 300,
                          "seed_video_ids": ["https://evil.example/watch?v=Fixture0001"]},
     "invalid_input"),
    ("create_playlist_from_proposal", {"proposal_id": "../../etc"}, "invalid_input"),
    ("create_playlist_from_proposal", {"proposal_id": "A" * 32}, "not_found"),
    ("cancel_playlist_proposal", {"proposal_id": "short"}, "invalid_input"),
])
def test_invalid_input_returns_error_envelope_without_provider_calls(
        fixture_provider, tool, args, code):
    [payload] = session(fixture_provider, [(tool, args)], elicitation_callback=answer("accept"))
    assert payload["ok"] is False and payload["error"]["code"] == code
    assert fixture_provider.calls == []


def test_unauthorised_user_gets_auth_required(fixtures_dir):
    provider = FixtureProvider.from_json(fixtures_dir / "provider.json", authorised=False)
    [payload] = session(provider, [("recommend_videos", {})])
    assert payload["error"]["code"] == "auth_required"
    assert "--authorise" in payload["error"]["next_action"]
