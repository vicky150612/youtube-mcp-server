"""Issue #77, defect D-05: tool arguments are not coerced before validation.

The MCP SDK validates arguments with pydantic. In lax mode it turned ``"5"``,
``true`` and ``2.0`` into integers and ``"yes"``, ``"on"`` or ``1`` into ``true``,
so ``allow_unknown_language="yes"`` silently opted in to unknown-language videos.
Strict types make each of these a rejected call with no provider calls.
"""

import asyncio

import pytest
from mcp import Client

from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.server import create_server

PROPOSE = {"topic": "cooking", "total_duration_s": 600, "max_video_s": 600}


def call(provider, tool, args):
    async def go():
        async with Client(create_server(provider, QuotaManager(QuotaLedger()))) as client:
            return await client.call_tool(tool, args)
    return asyncio.run(asyncio.wait_for(go(), timeout=30))


@pytest.mark.parametrize("tool, args", [
    ("find_similar_videos", {"video_ref": "Fixture0001", "n": "5"}),
    ("find_similar_videos", {"video_ref": "Fixture0001", "n": True}),
    ("find_similar_videos", {"video_ref": "Fixture0001", "n": 2.0}),
    ("find_similar_channels", {"channel_ref": "@fixtureclass", "n": "3"}),
    ("recommend_videos", {"n": False}),
    ("propose_playlist", PROPOSE | {"total_duration_s": "600"}),
    ("propose_playlist", PROPOSE | {"max_video_s": 600.0}),
    ("propose_playlist", PROPOSE | {"allow_unknown_language": "yes"}),
    ("propose_playlist", PROPOSE | {"allow_unknown_language": "on"}),
    ("propose_playlist", PROPOSE | {"allow_unknown_language": 1}),
    ("propose_playlist", PROPOSE | {"allow_unknown_language": "true"}),
])
def test_wrong_json_types_are_rejected_without_provider_calls(fixture_provider, tool, args):
    result = call(fixture_provider, tool, args)
    assert result.is_error
    assert fixture_provider.calls == []


def test_real_booleans_and_integers_still_work(fixture_provider):
    result = call(fixture_provider, "propose_playlist", PROPOSE | {"allow_unknown_language": True})
    proposal = result.structured_content["data"]["proposal"]
    assert proposal["unknown_language"] == ["Fixture0005"]


def test_schema_declares_integer_and_boolean_types(fixture_provider):
    async def go():
        async with Client(create_server(fixture_provider, QuotaManager(QuotaLedger()))) as c:
            return {t.name: t.input_schema for t in (await c.list_tools()).tools}
    schemas = asyncio.run(go())
    props = schemas["propose_playlist"]["properties"]
    assert props["total_duration_s"]["type"] == "integer"
    assert props["allow_unknown_language"]["type"] == "boolean"
    assert schemas["find_similar_videos"]["properties"]["n"]["type"] == "integer"
