"""Issue #8: MCP success/error envelopes (mcp/schemas.py)."""

import logging

from youtube_mcp.errors import NotFoundError
from youtube_mcp.mcp import schemas


def test_success_envelope():
    assert schemas.success({"a": 1}, "Done.") == {"ok": True, "data": {"a": 1}, "summary": "Done."}


def test_app_error_envelope():
    envelope = schemas.error(NotFoundError("Unknown video."))
    assert envelope == {"ok": False, "error": {
        "code": "not_found", "message": "Unknown video.", "next_action": "Check the identifier.",
    }}


def test_run_tool_success_and_app_error():
    assert schemas.run_tool("t", lambda: [1], "Listed.") == schemas.success([1], "Listed.")

    def fail():
        raise NotFoundError("Unknown video.")

    assert schemas.run_tool("t", fail, "x") == schemas.error(NotFoundError("Unknown video."))


def test_unexpected_exception_is_internal_error_without_details(caplog):
    def boom():
        raise RuntimeError("token=ya29.secret-value")

    with caplog.at_level(logging.ERROR, logger="youtube_mcp.tools"):
        envelope = schemas.run_tool("get_video_details", boom, "x")
    assert envelope["ok"] is False
    assert envelope["error"]["code"] == "internal_error"
    assert set(envelope["error"]) == {"code", "message", "next_action"}
    assert "secret" not in str(envelope)
    assert "Traceback" not in str(envelope)
    assert "get_video_details" in caplog.text and "RuntimeError" in caplog.text
    assert "secret" not in caplog.text
