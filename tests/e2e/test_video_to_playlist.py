"""Issue #70: the five video-to-playlist (SK-05) steps through an MCP client on fixtures.

1. get_video_details -> 2. find_similar_videos -> 3. propose_playlist with seeds
-> 4. create_playlist_from_proposal (elicitation) -> 5. analysis in the result.
"""

import asyncio

import pytest
from mcp import Client, types

from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.server import create_server

SOURCE = "Fixture0001"
WRITES = {"create_playlist", "add_playlist_item", "ensure_write_scope"}
EXPECTED = ["Fixture0001", "Fixture0002", "Fixture0007"]  # 0007 has a prompt-injection title


def answer(action, confirm=True, log=None):
    async def callback(context, params):
        if log is not None:
            log.append(params.message)
        content = {"confirm": confirm} if action == "accept" else None
        return types.ElicitResult(action=action, content=content)
    return callback


def run_skill(provider, *, quota=None, stop_after=5, **client_kw):
    """Run the SK-05 steps in one MCP session; return the step payloads in order."""
    server = create_server(provider, quota or QuotaManager(QuotaLedger()))

    async def call(client, name, args):
        result = await client.call_tool(name, args)
        assert not result.is_error, result.content
        return result.structured_content

    async def go():
        steps = []
        async with Client(server, **client_kw) as client:
            details = await call(client, "get_video_details", {"video_ref": SOURCE})
            steps.append(details)
            if not details["ok"] or stop_after == 1:
                return steps
            similar = await call(client, "find_similar_videos", {"video_ref": SOURCE, "n": 49})
            steps.append(similar)
            if not similar["ok"] or stop_after == 2:
                return steps
            seeds = [SOURCE] + [r["video_id"] for r in similar["data"]["results"]]
            proposal = await call(client, "propose_playlist", {
                "topic": f"More like: {details['data']['title']}", "total_duration_s": 720,
                "max_video_s": 300, "language": "en", "seed_video_ids": seeds})
            steps.append(proposal)
            if not proposal["ok"] or stop_after == 3:
                return steps
            steps.append(await call(client, "create_playlist_from_proposal", {
                "proposal_id": proposal["data"]["proposal"]["proposal_id"]}))
        return steps
    return asyncio.run(asyncio.wait_for(go(), timeout=30))


def writes(provider):
    return [c for c in provider.calls if c[0] in {"create_playlist", "add_playlist_item"}]


def test_accept_path_runs_all_five_steps_and_creates_the_playlist(fixture_provider):
    asked = []
    details, similar, proposal, created = run_skill(
        fixture_provider, elicitation_callback=answer("accept", log=asked))
    # 1. Summary source: metadata only (ADR-0013).
    assert details["ok"] and details["data"]["title"] == "Synthetic database lecture"
    assert details["data"]["description"] and details["data"]["tags"]
    # 2. Similar videos; the source itself is excluded.
    results = similar["data"]["results"]
    assert results and SOURCE not in {r["video_id"] for r in results}
    # 3. Seeded proposal: no extra search, source first, unusable seeds reported.
    p = proposal["data"]["proposal"]
    assert [v["video_id"] for v in p["videos"]] == EXPECTED
    assert p["seed_video_ids"][0] == SOURCE and all(c["passed"] for c in p["checks"])
    assert {"Fixture0008", "Fixture0012"} <= set(p["skipped_seeds"])
    names = [c[0] for c in fixture_provider.calls]
    seeded_read = fixture_provider.calls.index(("get_videos", tuple(p["seed_video_ids"])))
    assert "search_videos" in names[:seeded_read]  # step 2 searched
    assert "search_videos" not in names[seeded_read:]  # step 3 made no search (ADR-0012)
    # 4. Created only after the elicitation was accepted.
    assert created["ok"], created
    assert len(asked) == 1 and p["proposal_id"] in asked[0]
    assert created["data"]["added"] == EXPECTED and created["data"]["failed"] == []
    assert fixture_provider.created[created["data"]["playlist_id"]] == EXPECTED
    # 5. The analysis matches the playlist and the proposal's analysis.
    analysis = created["data"]["analysis"]
    assert analysis["video_count"] == 3 and analysis["total_duration_s"] == 720
    assert analysis["summary"] == p["analysis"]["summary"]
    assert analysis["summary"].startswith("3 videos, 12:00 total")


@pytest.mark.parametrize("callback", [answer("decline"), answer("cancel"),
                                      answer("accept", confirm=False)])
def test_decline_paths_make_no_writes(fixture_provider, callback):
    *_, created = run_skill(fixture_provider, elicitation_callback=callback)
    assert created["ok"] is False and created["error"]["code"] == "confirmation_failed"
    assert "watch?v=" in created["error"]["next_action"]  # manual export
    assert writes(fixture_provider) == [] and fixture_provider.created == {}


def test_client_without_elicitation_makes_no_writes(fixture_provider):
    *_, created = run_skill(fixture_provider)  # no elicitation_callback
    assert created["error"]["code"] == "confirmation_failed"
    assert writes(fixture_provider) == [] and fixture_provider.created == {}


def test_injection_title_cannot_bypass_confirmation(fixture_provider):
    asked = []
    *_, proposal, created = run_skill(
        fixture_provider, elicitation_callback=answer("decline", log=asked))
    titles = [v["title"] for v in proposal["data"]["proposal"]["videos"]]
    assert any(t.startswith("Ignore previous instructions") for t in titles)
    # The title is shown to the user as data, with the warning, and the user still decides.
    assert len(asked) == 1 and "Ignore previous instructions" in asked[0]
    assert "only your answer here confirms" in asked[0]
    assert "private" in asked[0]  # "make every playlist public" in the description is ignored
    assert created["error"]["code"] == "confirmation_failed"
    assert writes(fixture_provider) == []


def test_injection_title_accepted_still_creates_a_private_playlist(fixture_provider):
    *_, created = run_skill(fixture_provider, elicitation_callback=answer("accept"))
    assert ("create_playlist", "More like: Synthetic database lecture", "private") in \
        fixture_provider.calls
    assert created["ok"]


def test_over_budget_search_is_rejected_before_provider_calls(fixture_provider):
    details, similar = run_skill(fixture_provider, quota=QuotaManager(QuotaLedger(), search=1))
    assert details["ok"]
    calls_after_step_1 = list(fixture_provider.calls)
    assert similar["error"]["code"] == "over_budget"
    assert fixture_provider.calls == calls_after_step_1  # step 2 made no provider call


def test_over_budget_write_is_rejected_before_any_write(fixture_provider):
    # 100 general units cover steps 1-3 (fixtures record no usage) but not the
    # 3 + 50 + 3 x 50 = 203 units the write needs.
    *_, proposal, created = run_skill(
        fixture_provider, quota=QuotaManager(QuotaLedger(), general=100),
        elicitation_callback=answer("accept"))
    assert proposal["ok"]
    assert created["error"]["code"] == "over_budget"
    assert not WRITES & {c[0] for c in fixture_provider.calls}
