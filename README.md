# YouTube MCP Server

Python 3.12 stdio MCP server for YouTube discovery and account workflows.
See the [provider integration and live demo](docs/api/provider.md), the
[architecture and interface plan](docs/architecture/Architecture_and_Interface_Plan.md),
and the [contributor guide](AGENTS.md).

## Setup

Python 3.12 is required (`requires-python = ">=3.12,<3.13"`). Create the
virtual environment with a 3.12 interpreter: `py -3.12 -m venv .venv` on
Windows, or `python3.12 -m venv .venv` on POSIX. Activate it with
`.venv\Scripts\Activate.ps1` on Windows PowerShell or
`source .venv/bin/activate` on POSIX. Run all commands from the repository
root.

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
ruff check .
python scripts/validate_docs.py
python scripts/local_check.py
```

`local_check.py` builds the package, runs the tests and calls one tool on a
fixture-mode stdio server. It needs no Google credentials.

Tests live in `tests/unit`, `tests/integration` and `tests/e2e`, and each test
is marked by its directory, so `python -m pytest -m unit` runs only unit tests.
`tests/conftest.py` provides shared fixtures: `fixture_provider` (synthetic
`tests/fixtures/provider.json`), `fake_clock` and `fixtures_dir`. Tests never
call the live YouTube API.

Launch fixture mode with
`python -m youtube_mcp.server --fixtures tests/fixtures/provider.json`.
Live mode needs the environment variables listed in
[docs/api/provider.md](docs/api/provider.md). Keep client secret files and
tokens outside the repository.

## Tools

| Tool | Requirement | Writes |
| --- | --- | --- |
| `find_similar_videos(video_ref, n=10)` | FR-01 | No |
| `find_similar_channels(channel_ref, n=10)` | FR-02 | No |
| `recommend_videos(n=10, filters?)` | FR-03 | No |
| `analyse_engagement(periods?)` | FR-04 | No |
| `propose_playlist(topic, total_duration_s, max_video_s, language?, allow_unknown_language?)` | FR-05 | No |
| `create_playlist_from_proposal(proposal_id)` | FR-05 | Yes, after MCP elicitation confirms the exact proposal |
| `cancel_playlist_proposal(proposal_id)` | FR-05 | No |
| `get_video_details(video_ref)` | SK-05 | No |
| `auth_status()`, `get_quota_status()` | NFR-02/03 | No |

Every tool returns `{"ok": true, "data": ..., "summary": ...}` or
`{"ok": false, "error": {"code", "message", "next_action"}}`. Contracts are in
the [architecture plan](docs/architecture/Architecture_and_Interface_Plan.md)
Section 4. A client without form elicitation cannot create playlists; it gets a
`confirmation_failed` error with a manual export of the proposal.
