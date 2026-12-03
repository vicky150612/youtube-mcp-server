"""Issue #13: FR-05 propose phase with the fixture provider (no writes)."""

import dataclasses
from datetime import timedelta

import pytest

from youtube_mcp.errors import AuthRequiredError, ConstraintError, OverBudgetError
from youtube_mcp.models import PlaylistConstraints
from youtube_mcp.providers.fixture import FixtureProvider
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.services.playlist import PlaylistService, ProposalStore, proposal_digest

UC1 = "UC" + "0" * 21 + "1"
WRITES = {"create_playlist", "add_playlist_item", "ensure_write_scope"}


def service(provider, clock=None, **limits):
    return PlaylistService(provider, QuotaManager(QuotaLedger(), **limits), clock)


def constraints(**kw):
    return PlaylistConstraints(**{"topic": "database", "total_duration_s": 720,
                                  "max_video_s": 300, **kw})


def test_proposal_satisfies_constraints_and_makes_no_writes(fixture_provider, fake_clock):
    proposal = service(fixture_provider, fake_clock).propose(constraints())
    ids = [v.video_id for v in proposal.videos]
    assert sorted(ids) == ["Fixture0001", "Fixture0002", "Fixture0007"]
    assert all(v.duration_s <= 300 for v in proposal.videos)
    assert proposal.total_duration_s == 720
    assert all(check.passed for check in proposal.checks)
    assert [c.name for c in proposal.checks] == [
        "max_video_length", "total_within_tolerance", "language"]
    assert proposal.write_cost == 50 * 4
    assert proposal.unknown_language == ()
    assert not WRITES & {c[0] for c in fixture_provider.calls}
    assert sum(c[3] for c in fixture_provider.calls if c[0] == "search_videos") <= 2


def test_proposal_identity_digest_owner_and_expiry(fixture_provider, fake_clock):
    svc = service(fixture_provider, fake_clock)
    proposal = svc.propose(constraints())
    assert len(proposal.proposal_id) >= 22  # >= 128 bits, URL-safe base64
    assert proposal.digest == proposal_digest(proposal)
    assert len(proposal.digest) == 64
    assert proposal.owner == "synthetic-fixture-owner"
    assert proposal.expires_at == fake_clock.now() + timedelta(minutes=15)
    assert svc.store.get(proposal.proposal_id) == (proposal, "proposed")
    with pytest.raises(dataclasses.FrozenInstanceError):
        proposal.videos = ()


def test_digest_covers_content_but_not_id_or_expiry(fixture_provider, fake_clock):
    proposal = service(fixture_provider, fake_clock).propose(constraints())
    same = dataclasses.replace(proposal, proposal_id="other", expires_at=fake_clock.now())
    assert proposal_digest(same) == proposal.digest
    changed = dataclasses.replace(proposal, videos=proposal.videos[:-1])
    assert proposal_digest(changed) != proposal.digest


def test_ids_are_unique_and_new_proposal_supersedes_old(fixture_provider, fake_clock):
    svc = service(fixture_provider, fake_clock)
    first, second = svc.propose(constraints()), svc.propose(constraints())
    assert first.proposal_id != second.proposal_id
    assert svc.store.get(first.proposal_id)[1] == "superseded"
    assert svc.store.get(second.proposal_id)[1] == "proposed"


def test_language_filter(fixture_provider):
    proposal = service(fixture_provider).propose(
        constraints(language="es", total_duration_s=1500, max_video_s=1500))
    assert [v.video_id for v in proposal.videos] == ["Fixture0011"]


def unknown_language_provider():
    videos = [
        {"video_id": f"Known{i:06d}", "title": "Synthetic rust talk", "channel_id": UC1,
         "language": "en", "duration_s": 200} for i in range(2)
    ] + [{"video_id": "Unknown0001", "title": "Synthetic rust talk", "channel_id": UC1,
          "language": None, "duration_s": 200}]
    return FixtureProvider({"videos": videos})


def test_unknown_language_excluded_by_default():
    with pytest.raises(ConstraintError):
        service(unknown_language_provider()).propose(
            PlaylistConstraints("rust", 600, 200, language="en"))


def test_unknown_language_included_only_when_allowed_and_flagged():
    proposal = service(unknown_language_provider()).propose(
        PlaylistConstraints("rust", 600, 200, language="en", allow_unknown_language=True))
    assert proposal.unknown_language == ("Unknown0001",)
    assert "unknown-language video(s) included" in proposal.checks[2].detail


def test_impossible_target_is_constraint_error(fixture_provider):
    with pytest.raises(ConstraintError) as error:
        service(fixture_provider).propose(constraints(total_duration_s=43_200, max_video_s=600))
    assert "Broaden the topic" in error.value.next_action


def test_contradictory_constraints_rejected_before_provider_calls(fixture_provider):
    with pytest.raises(ConstraintError):
        service(fixture_provider).propose(constraints(total_duration_s=100, max_video_s=300))
    assert fixture_provider.calls == []


def test_unknown_or_unparseable_durations_are_never_selected(fixture_provider):
    proposal = service(fixture_provider).propose(
        constraints(topic="database podcast", total_duration_s=720))
    assert "Fixture0012" not in {v.video_id for v in proposal.videos}


def test_unauthorised_user_cannot_propose(fixture_provider):
    fixture_provider.sign_out()
    fixture_provider.calls.clear()
    with pytest.raises(AuthRequiredError):
        service(fixture_provider).propose(constraints())
    assert "search_videos" not in {c[0] for c in fixture_provider.calls}


def test_over_budget_makes_zero_provider_calls(fixture_provider):
    with pytest.raises(OverBudgetError):
        service(fixture_provider, search=1).propose(constraints())
    assert fixture_provider.calls == []


def test_deterministic_selection(fixture_provider, fake_clock):
    a = service(fixture_provider, fake_clock).propose(constraints())
    b = service(FixtureProvider(fixture_provider.data), fake_clock).propose(constraints())
    assert a.videos == b.videos and a.digest == b.digest


def test_store_transition_is_atomic():
    store = ProposalStore()
    assert store.get("missing") is None
    assert not store.transition("missing", "proposed", "creating")


# Issue #64 (ADR-0012): proposals built from seed videos.

SEEDS = ("Fixture0002", "Fixture0001", "Fixture0007", "Fixture0003")


def test_seeded_proposal_uses_one_videos_list_and_no_search(fixture_provider, fake_clock):
    proposal = service(fixture_provider, fake_clock).propose(
        constraints(topic="My database mix", seed_video_ids=SEEDS))
    assert [v.video_id for v in proposal.videos] == ["Fixture0002", "Fixture0001", "Fixture0007"]
    assert proposal.total_duration_s == 720 and all(c.passed for c in proposal.checks)
    assert proposal.constraints.seed_video_ids == SEEDS and proposal.skipped_seeds == ()
    assert [c[0] for c in fixture_provider.calls] == ["account_fingerprint", "get_videos"]
    assert fixture_provider.calls[1][1] == SEEDS


def test_seeded_proposal_digest_covers_the_seed_list(fixture_provider, fake_clock):
    proposal = service(fixture_provider, fake_clock).propose(constraints(seed_video_ids=SEEDS))
    other = dataclasses.replace(proposal, constraints=dataclasses.replace(
        proposal.constraints, seed_video_ids=SEEDS[:3]))
    assert proposal.digest == proposal_digest(proposal) != proposal_digest(other)


# Issue #66: negative and safety tests for the seeded path (TQ-04, TQ-06).

def test_seeded_over_budget_makes_zero_provider_calls(fixture_provider):
    with pytest.raises(OverBudgetError):
        service(fixture_provider, general=1).propose(constraints(seed_video_ids=SEEDS))
    assert fixture_provider.calls == []


def test_seeded_path_needs_no_search_quota(fixture_provider):
    proposal = service(fixture_provider, search=0).propose(constraints(seed_video_ids=SEEDS))
    assert len(proposal.videos) == 3
    assert "search_videos" not in {c[0] for c in fixture_provider.calls}


def test_seeded_unknown_cost_fails_closed_before_provider_calls(fixture_provider, monkeypatch):
    from youtube_mcp.errors import UnknownCostError
    from youtube_mcp.quota import manager
    monkeypatch.delitem(manager.COSTS, "videos.list")
    with pytest.raises(UnknownCostError):
        service(fixture_provider).propose(constraints(seed_video_ids=SEEDS))
    assert fixture_provider.calls == []


def test_private_deleted_and_unusable_seeds_are_skipped(fixture_provider):
    seeds = ("Fixture0004",   # private
             "Deleted0001",   # deleted: not returned by videos.list
             "Fixture0012",   # unknown duration
             "Fixture0006",   # unparseable duration
             "Fixture0009",   # longer than max_video_s
             *SEEDS)
    proposal = service(fixture_provider).propose(constraints(seed_video_ids=seeds))
    assert proposal.skipped_seeds == seeds[:5]
    assert [v.video_id for v in proposal.videos] == ["Fixture0002", "Fixture0001", "Fixture0007"]


def test_wrong_language_seed_is_skipped_and_unknown_needs_opt_in(fixture_provider):
    seeds = ("Fixture0011", "Fixture0005", *SEEDS)  # Spanish, unknown language
    c = constraints(total_duration_s=720, max_video_s=700, language="en", seed_video_ids=seeds)
    proposal = service(fixture_provider).propose(c)
    assert proposal.skipped_seeds == ("Fixture0011", "Fixture0005")
    allowed = service(fixture_provider).propose(
        dataclasses.replace(c, allow_unknown_language=True))
    assert allowed.skipped_seeds == ("Fixture0011",)
    assert allowed.unknown_language == ("Fixture0005",)


def test_seeds_that_cannot_reach_the_target_are_impossible_constraints(fixture_provider):
    with pytest.raises(ConstraintError) as error:
        service(fixture_provider).propose(
            constraints(total_duration_s=3600, max_video_s=600, seed_video_ids=SEEDS))
    assert "among the seed videos" in error.value.message
    assert "Add more seed videos" in error.value.next_action


def test_only_unusable_seeds_is_impossible_and_never_searches(fixture_provider):
    with pytest.raises(ConstraintError):
        service(fixture_provider).propose(constraints(seed_video_ids=("Fixture0004",)))
    assert "search_videos" not in {c[0] for c in fixture_provider.calls}


def test_seeded_proposal_is_deterministic(fixture_provider, fake_clock):
    a = service(fixture_provider, fake_clock).propose(constraints(seed_video_ids=SEEDS))
    b = service(FixtureProvider(fixture_provider.data), fake_clock).propose(
        constraints(seed_video_ids=SEEDS))
    assert a.videos == b.videos and a.digest == b.digest
