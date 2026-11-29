"""Success and error envelopes returned by every MCP tool.

See ``docs/architecture/Architecture_and_Interface_Plan.md`` Sections 4 and 5:

- success: ``{"ok": true, "data": {...}, "summary": "..."}``
- error:   ``{"ok": false, "error": {"code", "message", "next_action"}}``

``AppError`` becomes its own envelope. Any other exception becomes
``internal_error``; the client never sees its message or stack trace, and the
log records only the tool name and exception type, never tokens or secrets.
"""

import logging
from collections.abc import Callable
from typing import Any

from youtube_mcp.errors import AppError

__all__ = ["Envelope", "error", "internal_error", "run_tool", "success"]

Envelope = dict[str, Any]

log = logging.getLogger("youtube_mcp.tools")


def success(data: Any, summary: str) -> Envelope:
    return {"ok": True, "data": data, "summary": summary}


def error(exc: AppError) -> Envelope:
    return {"ok": False, "error": exc.as_dict()}


def internal_error() -> Envelope:
    return error(AppError("An unexpected error occurred."))


def run_tool(name: str, action: Callable[[], Any], summary: str) -> Envelope:
    """Run ``action`` and wrap its result, or any failure, in an envelope."""
    try:
        return success(action(), summary)
    except AppError as exc:
        return error(exc)
    except Exception as exc:  # noqa: BLE001 - every unexpected failure becomes internal_error
        log.error("Tool %s failed with %s", name, type(exc).__name__)
        return internal_error()
