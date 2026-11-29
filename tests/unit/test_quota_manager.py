"""Issue #18: quota cost table, budget checks, Pacific reset and exhaustion."""

import threading
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from conftest import FakeClock

from youtube_mcp.errors import OverBudgetError, UnknownCostError
from youtube_mcp.models import QuotaCost
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager

PACIFIC = ZoneInfo("America/Los_Angeles")
READS = ("videos.list", "channels.list", "playlistItems.list", "playlists.list",
         "subscriptions.list", "videoCategories.list")


def pacific(*args):
    return datetime(*args, tzinfo=PACIFIC).astimezone(UTC)


def manager(start=None, **limits):
    clock = FakeClock(start or pacific(2026, 6, 15, 12, 0))
    return QuotaManager(QuotaLedger(), clock, **limits), clock


@pytest.mark.parametrize("op", READS)
def test_reads_cost_one_general_unit(op):
    quota, _ = manager()
    assert quota.cost_of(op) == QuotaCost(general=1)
    assert quota.cost_of(op, calls=24) == QuotaCost(general=24)


def test_search_and_write_costs():
    quota, _ = manager()
    assert quota.cost_of("search.list") == QuotaCost(search=1)
    assert quota.cost_of("search.list", calls=2) == QuotaCost(search=2)
    assert quota.cost_of("playlists.insert") == QuotaCost(general=50)
    assert quota.cost_of("playlistItems.insert", calls=3) == QuotaCost(general=150)


@pytest.mark.parametrize("op, calls", [
    ("videos.delete", 1), ("search", 1), ("", 1), ("videos.list", 0),
    ("videos.list", -1), ("videos.list", True), ("videos.list", 1.0),
])
def test_unknown_operation_or_count_fails_closed(op, calls):
    quota, _ = manager()
    with pytest.raises(UnknownCostError):
        quota.cost_of(op, calls=calls)


def test_check_does_not_consume_and_record_does():
    quota, _ = manager()
    quota.check(QuotaCost(general=10))
    assert quota.status().general_remaining == 10_000
    assert quota.record(QuotaCost(general=10, search=1)) == "2026-06-15"
    status = quota.status()
    assert (status.general_remaining, status.search_remaining) == (9_990, 99)


def test_over_budget_raises_and_records_nothing():
    quota, _ = manager(general=5, search=1)
    quota.record(QuotaCost(general=4))
    with pytest.raises(OverBudgetError):
        quota.check(QuotaCost(general=2))
    with pytest.raises(OverBudgetError):
        quota.record(QuotaCost(general=2, search=1))
    status = quota.status()
    assert (status.general_remaining, status.search_remaining) == (1, 1)
    quota.record(QuotaCost(general=1))  # exactly the remaining budget is allowed
    assert quota.status().general_remaining == 0


@pytest.mark.parametrize("cost", [QuotaCost(general=-1), QuotaCost(search=1.5)])
def test_invalid_costs_fail_closed(cost):
    quota, _ = manager()
    with pytest.raises(UnknownCostError):
        quota.check(cost)


def test_resets_at_midnight_pacific_not_utc():
    quota, clock = manager(pacific(2026, 6, 15, 16, 59))  # 23:59 UTC
    quota.record(QuotaCost(general=100))
    clock.advance(minutes=1)  # UTC midnight: same Pacific day
    assert quota.status().general_remaining == 9_900
    clock.value = pacific(2026, 6, 15, 23, 59)
    assert quota.status().general_remaining == 9_900
    clock.advance(minutes=1)
    assert quota.status().general_remaining == 10_000


@pytest.mark.parametrize("now, reset", [
    (pacific(2026, 3, 7, 12, 0), "2026-03-08T00:00:00-08:00"),  # before DST starts
    (pacific(2026, 3, 8, 12, 0), "2026-03-09T00:00:00-07:00"),  # DST day
    (pacific(2026, 11, 1, 12, 0), "2026-11-02T00:00:00-08:00"),  # DST ends
])
def test_resets_at_is_next_pacific_midnight_across_dst(now, reset):
    quota, _ = manager(now)
    assert quota.status().resets_at.isoformat() == reset


def test_quota_exceeded_exhausts_bucket_until_reset():
    quota, clock = manager()
    quota.mark_exhausted("search")
    status = quota.status()
    assert status.search_remaining == 0 and status.general_remaining == 10_000
    with pytest.raises(OverBudgetError):
        quota.check(quota.cost_of("search.list"))
    quota.check(quota.cost_of("videos.list"))
    clock.value = pacific(2026, 6, 16, 0, 0)
    assert quota.status().search_remaining == 100


def test_mark_exhausted_never_lowers_recorded_usage():
    quota, _ = manager(general=10)
    quota.record(QuotaCost(general=4))
    quota.mark_exhausted("general")
    quota.mark_exhausted("general")
    assert quota.status().general_remaining == 0


def test_tool_scope_caps_search_pages_and_nests():
    quota, _ = manager()
    with quota.tool_scope():
        quota.record(quota.cost_of("search.list"))
        with quota.tool_scope():
            quota.record(quota.cost_of("search.list"))
            with pytest.raises(OverBudgetError):
                quota.check(quota.cost_of("search.list"))
    with quota.tool_scope():  # a new invocation gets a fresh cap
        quota.check(quota.cost_of("search.list", calls=2))
    assert quota.status().search_remaining == 98


@pytest.mark.parametrize("limits", [{"general": -1}, {"search": 1.5}, {"videos_insert": "100"}])
def test_rejects_invalid_limits(limits):
    with pytest.raises(ValueError):
        manager(**limits)


def test_concurrent_reservations_never_overspend():
    quota, _ = manager(general=10)
    results = []

    def reserve():
        try:
            quota.record(QuotaCost(general=1))
            results.append(True)
        except OverBudgetError:
            results.append(False)

    threads = [threading.Thread(target=reserve) for _ in range(40)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert results.count(True) == 10
    assert quota.status().general_remaining == 0


def test_ledger_persists_between_managers(tmp_path):
    clock = FakeClock(pacific(2026, 6, 15, 12, 0))
    first = QuotaManager(QuotaLedger(tmp_path / "q.sqlite3"), clock)
    first.record(QuotaCost(general=7))
    first.ledger.close()
    second = QuotaManager(QuotaLedger(tmp_path / "q.sqlite3"), clock)
    assert second.status().general_remaining == 9_993
    second.ledger.close()


def test_default_clock_is_timezone_aware():
    status = QuotaManager(QuotaLedger()).status()
    assert status.resets_at.tzinfo is not None
    assert status.resets_at - datetime.now(UTC) <= timedelta(hours=25)
