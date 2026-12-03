# YouTube MCP Server

Python 3.12 stdio MCP server for YouTube discovery and account workflows.

| Read | For |
| --- | --- |
| [MCP tool reference](docs/api/tools.md) | users and client setup |
| [Provider integration and live mode](docs/api/provider.md) | live configuration |
| [System design and UML](docs/architecture/System_Design.md) | architecture and diagrams |
| [Architecture and interface plan](docs/architecture/Architecture_and_Interface_Plan.md) | exact contracts |
| [ADRs](docs/adr/README.md) | design decisions |
| [Testing and skill evaluations](docs/testing/README.md) | tests, evaluations, defects |
| [Development plan](docs/development-plan.md), [traceability](docs/traceability.md), [changelog](CHANGELOG.md) | process |
| [Contributor guide](AGENTS.md) | rules for contributors and AI assistants |

## Setup

Python 3.12 is required (`requires-python = ">=3.12,<3.13"`). Create the
virtual environment with a 3.12 interpreter: `py -3.12 -m venv .venv` on
Windows, or `python3.12 -m venv .venv` on POSIX. Activate it with
`.venv\Scripts\Activate.ps1` on Windows PowerShell or
`source .venv/bin/activate` on POSIX. Run all commands from the repository
root.

```bash
python -m pip install -c constraints.txt -e ".[dev]"
python -m pytest -q
ruff check .
python scripts/validate_docs.py
python scripts/local_check.py
```

`constraints.txt` pins the versions CI uses; installing without `-c
constraints.txt` also works but may pick newer releases. `local_check.py` reports five steps: build, tests, start the fixture-mode
stdio server, call one read-only tool, and the overall result. It needs no
Google credentials and uses no quota.

## Agent Skills

| Skill | Purpose | Helper |
| --- | --- | --- |
| [`brain-ingest`](skills/brain-ingest/SKILL.md) | add research notes to the Brain | - |
| [`brain-refine`](skills/brain-refine/SKILL.md) | file notes in PARA, merge duplicates, fix links | `scripts/brain_audit.py` |
| [`brain-query`](skills/brain-query/SKILL.md) | answer from the Brain with citations; draft ADRs | `scripts/brain_search.py` |
| [`local-check`](skills/local-check/SKILL.md) | confirm the project works on this machine | `scripts/local_check.py` |
| [`video-to-playlist`](skills/video-to-playlist/SKILL.md) | summarise a video, find similar ones, propose and (after confirmation) create a playlist, show an analysis | MCP tools |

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
| `propose_playlist(topic, total_duration_s, max_video_s, language?, allow_unknown_language?, seed_video_ids?)` | FR-05 | No |
| `create_playlist_from_proposal(proposal_id)` | FR-05 | Yes, after MCP elicitation confirms the exact proposal |
| `cancel_playlist_proposal(proposal_id)` | FR-05 | No |
| `get_video_details(video_ref)` | SK-05 | No |
| `auth_status()`, `get_quota_status()` | NFR-02/03 | No |

Every tool returns `{"ok": true, "data": ..., "summary": ...}` or
`{"ok": false, "error": {"code", "message", "next_action"}}`. Contracts are in
the [architecture plan](docs/architecture/Architecture_and_Interface_Plan.md)
Section 4. A client without form elicitation cannot create playlists; it gets a
`confirmation_failed` error with a manual export of the proposal.
