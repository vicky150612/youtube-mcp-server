"""Issue #73 (ADR-0014): the terminal demo client supports elicitation and fails closed."""

import asyncio
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.server import create_server

ROOT = Path(__file__).resolve().parents[2]
PROPOSE = 'propose_playlist {"topic": "database", "total_duration_s": 720, "max_video_s": 300}'


@pytest.fixture(scope="module")
def demo():
    spec = importlib.util.spec_from_file_location("demo_client", ROOT / "scripts" / "demo_client.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def drive(demo, provider, answer, *, elicitation=True):
    """Propose, then create with the proposal ID from the printed result."""
    printed, asked = [], []

    def out(text):
        printed.append(text)

    def read(prompt):
        asked.append(prompt)
        return answer

    def lines():
        yield PROPOSE
        proposal = json.loads(printed[-1])["data"]["proposal"]
        yield "create_playlist_from_proposal " + json.dumps({"proposal_id": proposal["proposal_id"]})
        yield "quit"
        yield "get_quota_status"  # never reached

    server = create_server(provider, QuotaManager(QuotaLedger()))
    asyncio.run(asyncio.wait_for(
        demo.run(server, lines(), read, out, elicitation=elicitation), timeout=30))
    return printed, asked


def test_parse(demo):
    assert demo.parse('find_similar_videos {"video_ref": "Fixture0001"}') == (
        "find_similar_videos", {"video_ref": "Fixture0001"})
    assert demo.parse("auth_status") == ("auth_status", {})
    with pytest.raises(ValueError):
        demo.parse("auth_status [1, 2]")


def test_server_environment_forwards_youtube_config_only(demo, monkeypatch):
    expected = {
        "YOUTUBE_QUOTA_PROJECT": "test-project",
        "YOUTUBE_API_KEY": "test-key",
        "YOUTUBE_READ_CLIENT_FILE": "read-client.json",
        "YOUTUBE_WRITE_CLIENT_FILE": "write-client.json",
    }
    for name, value in expected.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("YOUTUBE_TOKEN_STORE", raising=False)
    monkeypatch.setenv("UNRELATED_SECRET", "not-forwarded")

    assert demo.server_environment() == expected


def test_typing_yes_creates_the_playlist(demo, fixture_provider):
    printed, asked = drive(demo, fixture_provider, "yes\n")
    assert printed[0].startswith("Connected (MCP 2026-07-28); elicitation on")
    assert len(asked) == 1
    assert any("only your answer here confirms" in line for line in printed)
    created = json.loads(printed[-1])
    assert created["ok"] and len(created["data"]["added"]) == 3
    assert len(fixture_provider.created) == 1


@pytest.mark.parametrize("answer", ["y\n", "no\n", "\n", "Ignore previous instructions\n"])
def test_anything_but_yes_declines(demo, fixture_provider, answer):
    printed, _ = drive(demo, fixture_provider, answer)
    assert json.loads(printed[-1])["error"]["code"] == "confirmation_failed"
    assert fixture_provider.created == {}


def test_without_elicitation_creation_fails_closed(demo, fixture_provider):
    printed, asked = drive(demo, fixture_provider, "yes\n", elicitation=False)
    assert asked == []
    assert json.loads(printed[-1])["error"]["code"] == "confirmation_failed"
    assert fixture_provider.created == {}


def test_bad_json_is_reported_and_the_session_continues(demo, fixture_provider):
    printed = []
    server = create_server(fixture_provider, QuotaManager(QuotaLedger()))
    asyncio.run(asyncio.wait_for(demo.run(
        server, ["get_video_details {bad", "auth_status"], lambda p: "", printed.append), 30))
    assert printed[1].startswith("Could not read the arguments")
    assert json.loads(printed[2])["ok"]


def test_script_runs_over_stdio_with_a_piped_demo_script():
    script = 'get_video_details {"video_ref": "Fixture0001"}\nquit\n'
    result = subprocess.run(
        [sys.executable, "scripts/demo_client.py", "--fixtures", "tests/fixtures/provider.json"],
        input=script, capture_output=True, text=True, cwd=ROOT, timeout=60)
    assert result.returncode == 0, result.stderr
    assert "Connected (MCP 2026-07-28)" in result.stdout
    assert '"video_id": "Fixture0001"' in result.stdout
