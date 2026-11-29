"""Issue #8: the MCP server starts, lists read-only tools and returns envelopes."""

import asyncio
import sys

from mcp import Client, StdioServerParameters

from youtube_mcp.errors import AppError
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.server import create_server

TOOLS = {"auth_status", "get_quota_status", "get_video_details"}


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, timeout=30))


def call(server, name, args=None):
    async def go():
        async with Client(server) as client:
            return await client.call_tool(name, args or {})
    result = run(go())
    assert not result.is_error, result.content
    return result.structured_content


def test_stdio_server_starts_and_lists_read_only_tools(fixtures_dir):
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "youtube_mcp.server", "--fixtures", str(fixtures_dir / "provider.json")],
    )

    async def go():
        async with Client(params) as client:
            return (await client.list_tools()).tools

    tools = {tool.name: tool for tool in run(go())}
    assert TOOLS <= set(tools)
    for name in TOOLS:
        assert tools[name].annotations.read_only_hint is True, name


def test_success_envelope(fixture_provider):
    payload = call(create_server(fixture_provider, QuotaManager(QuotaLedger())),
                   "get_video_details", {"video_ref": "Fixture0001"})
    assert payload["ok"] is True
    assert payload["data"]["video_id"] == "Fixture0001"
    assert payload["summary"]


def test_app_error_envelope_and_no_provider_call(fixture_provider):
    payload = call(create_server(fixture_provider, QuotaManager(QuotaLedger())),
                   "get_video_details", {"video_ref": "not a video"})
    assert payload == {"ok": False, "error": {
        "code": "invalid_input",
        "message": payload["error"]["message"],
        "next_action": "Check the input.",
    }}
    assert fixture_provider.calls == []


class ExplodingProvider:
    def auth_status(self):
        raise RuntimeError("refresh_token=1//secret")


def test_unexpected_exception_becomes_internal_error():
    payload = call(create_server(ExplodingProvider(), QuotaManager(QuotaLedger())), "auth_status")
    assert payload["ok"] is False
    assert payload["error"]["code"] == AppError.code == "internal_error"
    assert "secret" not in str(payload)
    assert "Traceback" not in str(payload)
