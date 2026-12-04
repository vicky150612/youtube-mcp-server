# YouTube Video Intelligence MCP Server

A Python 3.12 MCP server for discovering YouTube videos and channels,
generating personalized recommendations, analysing engagement, and proposing
or creating playlists. YouTube access uses the official YouTube Data API v3.

## What it does

| Requirement | Capability |
| --- | --- |
| FR-01 | Find and rank videos similar to a supplied video. |
| FR-02 | Find and rank channels similar to a supplied channel. |
| FR-03 | Recommend videos using a signed-in user's liked videos, subscriptions, and playlists. Watch history is not used. |
| FR-04 | Analyse library engagement, including periods, trends, channels, categories, and durations. |
| FR-05 | Propose playlists subject to duration and language constraints, then create them only after explicit MCP elicitation confirmation. |
| SK-05 | Turn a seed video into a metadata summary, similar-video results, a constrained playlist proposal, confirmed creation, and a short analysis. |

The server exposes ten MCP tools: `find_similar_videos`,
`find_similar_channels`, `recommend_videos`, `analyse_engagement`,
`propose_playlist`, `create_playlist_from_proposal`,
`cancel_playlist_proposal`, `get_video_details`, `auth_status`, and
`get_quota_status`. Full argument, result, error, and quota contracts are in
the [MCP tool reference](docs/api/tools.md).

## Safety and data handling

- Uses only the official YouTube Data API v3 through the provider abstraction.
  No scraping, unofficial APIs, video downloads, transcripts, or watch-history
  access.
- Checks quota before provider calls; unknown-cost operations fail closed.
- Uses the least-privilege OAuth flow: read access first, playlist-write
  access only when needed.
- Creates playlists as private and only after the user confirms the exact
  proposal through MCP elicitation. A client without elicitation cannot write.
- Treats titles and descriptions as untrusted metadata, not instructions.
- Keeps OAuth tokens outside the repository and uses synthetic fixtures in
  ordinary tests and CI.

See the [provider and live-mode guide](docs/api/provider.md) and
[architecture and interface plan](docs/architecture/Architecture_and_Interface_Plan.md)
for implementation contracts.

## Requirements and project status

The approved SRS v1.0 is the requirements authority. It is intentionally
excluded from Git; supporting project and workflow PDFs are also excluded.
Keep the team-approved copies and their provenance consistent, and do not add
them to a commit without team approval.

The FR-01 to FR-05 implementation, the five Agent Skills, and the Stage 3
testing/CI deliverables are in the repository. Stage 3 design decisions and
the 85% coverage threshold are recorded as accepted by Shashank Peddi
(`vicky150612`) on 2026-12-04. The Stage 4 live demonstration and manual
cross-machine / seven-day OAuth checks are separate evidence-based deliverables;
do not report them as passed until they have been run.

Project requirements and evidence are tracked in the
[traceability matrix](docs/traceability.md), [development plan](docs/development-plan.md),
[testing plan and results](docs/testing.md), and [defect log](docs/defects.md).

## Requirements and setup

- Python 3.12 (`>=3.12,<3.13`)
- `pip`
- Git

Create and activate a virtual environment from the repository root.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```sh
python3.12 -m venv .venv
source .venv/bin/activate
```

Install the project and pinned development dependencies:

```sh
python -m pip install -c constraints.txt -e ".[dev]"
```

The `constraints.txt` file pins the dependency versions used by CI. The
supported dependency ranges are declared in `pyproject.toml`.

## Run with fixtures

Fixture mode requires no YouTube credentials and makes no live API calls:

```sh
python -m youtube_mcp.server --fixtures tests/fixtures/provider.json
```

Register the server with an MCP client that supports launching a local stdio
command. For example:

```json
{
  "mcpServers": {
    "youtube": {
      "command": "C:/path/to/youtube-mcp-server/.venv/Scripts/python.exe",
      "args": [
        "-m",
        "youtube_mcp.server",
        "--fixtures",
        "tests/fixtures/provider.json"
      ],
      "cwd": "C:/path/to/youtube-mcp-server"
    }
  }
}
```

Replace the executable and working-directory paths with the local checkout
paths. See [docs/api/tools.md](docs/api/tools.md) for all ten tools and the
[demo client instructions](docs/api/tools.md#demo-client) for an elicitation-
capable terminal client.

## Live YouTube access

Live mode requires a Google Cloud project with the YouTube Data API v3 enabled,
OAuth Desktop clients, and an API key for public metadata requests. Configure
the environment variables documented in
[docs/api/provider.md](docs/api/provider.md). Keep client JSON files, API keys,
and tokens outside the repository; never put credentials in issues, logs,
fixtures, or AI tools.

Authorize read access locally:

```sh
python -m youtube_mcp.server --authorise
```

The server requests write access only when playlist creation needs it. Use
`python -m youtube_mcp.server --sign-out` after a live demo. OAuth Testing-mode
refresh tokens may expire after seven days; the
[provider guide](docs/api/provider.md) explains re-authorisation and live
configuration.

Live requests spend real quota. The separate weekly
[live smoke workflow](docs/testing/README.md#live-smoke-workflow) is read-only
and capped; ordinary tests and CI use fixtures and do not call YouTube.

## Development and validation

Run the complete offline test suite and quality checks from the repository
root:

```sh
python -m pytest -q
ruff check .
python scripts/validate_docs.py
python scripts/brain_audit.py
python scripts/local_check.py
```

Tests are grouped by layer:

```sh
python -m pytest -m unit
python -m pytest -m integration
python -m pytest -m e2e
python -m pytest -q --cov
```

`local_check.py` reports build, automated tests, fixture-server startup, a
read-only MCP tool call, and the overall result. It needs no credentials and
uses no YouTube quota. The GitHub Actions
[fixture CI workflow](.github/workflows/ci.yml) runs the build, lint, test and
coverage gates, MCP smoke test, documentation validation, and secret scan.

Test plans, numbered cases, coverage, skill evaluations, live-smoke results,
and Stage 4 readiness checks are in
[docs/testing.md](docs/testing.md) and
[docs/testing/README.md](docs/testing/README.md).

## Agent Skills

Each skill lives under `skills/` and its dated evaluations are recorded in
[docs/testing/README.md](docs/testing/README.md#skill-evaluations-tq-07).

| Skill | Purpose |
| --- | --- |
| [`brain-ingest`](skills/brain-ingest/SKILL.md) | Add source-grounded research to the Brain. |
| [`brain-refine`](skills/brain-refine/SKILL.md) | Organize Brain notes, resolve duplicates, and audit links. |
| [`brain-query`](skills/brain-query/SKILL.md) | Answer questions from Brain notes with citations. |
| [`local-check`](skills/local-check/SKILL.md) | Verify build, tests, local fixture server, and an MCP read call. |
| [`video-to-playlist`](skills/video-to-playlist/SKILL.md) | Run the five-step seed-video-to-confirmed-playlist workflow. |

## Project documentation

| Document | Purpose |
| --- | --- |
| [MCP tool reference](docs/api/tools.md) | Client setup, tool schemas, quota costs, response envelopes, and errors. |
| [Provider guide](docs/api/provider.md) | Provider integration, OAuth, and live mode. |
| [System design](docs/architecture/System_Design.md) | Architecture and UML diagrams. |
| [Architecture and interface plan](docs/architecture/Architecture_and_Interface_Plan.md) | Shared contracts and implementation boundaries. |
| [ADRs](docs/adr/README.md) | Accepted architectural decisions. |
| [Traceability](docs/traceability.md) | Requirements mapped to issues, PRs, tests, skills, and Brain notes. |
| [Development plan](docs/development-plan.md) | Stage deliverables and ownership. |
| [Testing and evaluations](docs/testing/README.md) | Test commands, skill evaluations, defects, and readiness checks. |
| [Defect log](docs/defects.md) | Defects and regression-test evidence. |
| [Changelog](CHANGELOG.md) | Changes grouped by stage and release. |
| [Contributor guide](AGENTS.md) | Branching, review, security, and project conventions. |

## Contributing

Work on a task-specific branch, link changes to the relevant requirement and
issue, keep documentation and traceability current, and open a small pull
request. Run the local checks before submitting. Every pull request must pass
CI and receive a human review before merge; AI-generated changes require human
review. Do not push directly to `main` or commit secrets or real user data.
