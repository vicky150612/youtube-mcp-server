"""Terminal MCP demo client for the Stage 4 demo (ADR-0014).

Starts the YouTube MCP server over stdio with the official MCP Python SDK, runs
the tool calls you type, and shows every playlist confirmation question so that
you, not the client, answer it. One session keeps proposals alive between calls.

    python scripts/demo_client.py --fixtures tests/fixtures/provider.json
    mcp> get_video_details {"video_ref": "Fixture0001"}
    mcp> propose_playlist {"topic": "database", "total_duration_s": 720, "max_video_s": 300}
    mcp> create_playlist_from_proposal {"proposal_id": "<id from the proposal>"}
    mcp> quit

Each line is a tool name and optional JSON arguments. Lines can also be piped in
from a file (a demo script). Only typing ``yes`` at the confirmation question
accepts it; anything else declines. ``--no-elicitation`` connects without
elicitation support to show that creation then fails closed. Omit
``--fixtures`` for live mode after ``python -m youtube_mcp.server --authorise``.
"""

import argparse
import asyncio
import json
import os
import sys

from mcp import Client, StdioServerParameters, types

PROMPT = "mcp> "
SERVER_ENV_VARS = (
    "YOUTUBE_QUOTA_PROJECT",
    "YOUTUBE_API_KEY",
    "YOUTUBE_READ_CLIENT_FILE",
    "YOUTUBE_WRITE_CLIENT_FILE",
    "YOUTUBE_TOKEN_STORE",
)


def server_environment() -> dict[str, str]:
    return {
        name: value
        for name in SERVER_ENV_VARS
        if (value := os.environ.get(name)) is not None
    }


def parse(line: str) -> tuple[str, dict]:
    """Split ``tool {json}`` into the tool name and its argument object."""
    name, _, rest = line.strip().partition(" ")
    args = json.loads(rest) if rest.strip() else {}
    if not isinstance(args, dict):
        raise ValueError("Arguments must be a JSON object.")
    return name, args


def confirmation(read, out):
    """Elicitation callback: show the server's exact question and ask the person."""
    async def callback(context, params):
        out("\n--- The server asks you to confirm ---")
        out(params.message)
        answer = read("Type 'yes' to create exactly this playlist, anything else to decline: ")
        if answer.strip().lower() == "yes":
            return types.ElicitResult(action="accept", content={"confirm": True})
        return types.ElicitResult(action="decline")
    return callback


async def run(target, lines, read, out=print, *, elicitation=True):
    """Run each line as a tool call in one session; ``target`` is stdio params or a server."""
    options = {"elicitation_callback": confirmation(read, out)} if elicitation else {}
    async with Client(target, **options) as client:
        tools = sorted(tool.name for tool in (await client.list_tools()).tools)
        out(f"Connected (MCP {client.protocol_version}); elicitation "
            f"{'on' if elicitation else 'off'}. Tools: {', '.join(tools)}")
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line in {"quit", "exit"}:
                break
            try:
                name, args = parse(line)
            except ValueError as error:  # json.JSONDecodeError is a ValueError
                out(f"Could not read the arguments: {error}")
                continue
            result = await client.call_tool(name, args)
            if result.is_error:
                out("Tool error: " + " ".join(getattr(c, "text", "") for c in result.content))
            else:
                out(json.dumps(result.structured_content, indent=2, ensure_ascii=False))


def stdin_lines(interactive: bool):
    while True:
        if interactive:
            print(PROMPT, end="", flush=True)
        line = sys.stdin.readline()
        if not line:
            return
        if not interactive:
            print(PROMPT + line.rstrip())
        yield line


def read_answer(prompt: str) -> str:
    print(prompt, end="", flush=True)
    return sys.stdin.readline()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--fixtures", help="synthetic provider JSON (no Google account needed)")
    parser.add_argument("--no-elicitation", action="store_true",
                        help="connect without elicitation support (creation must fail closed)")
    args = parser.parse_args(argv)
    server_args = ["-m", "youtube_mcp.server"]
    if args.fixtures:
        server_args += ["--fixtures", args.fixtures]
    params = StdioServerParameters(
        command=sys.executable, args=server_args, env=server_environment())
    asyncio.run(run(params, stdin_lines(sys.stdin.isatty()), read_answer,
                    elicitation=not args.no_elicitation))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
