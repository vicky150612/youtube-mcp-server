"""Issue #12: FR-04 engagement analysis with the fixture provider."""

from datetime import date

import pytest

from youtube_mcp.errors import (
    AuthRequiredError, InsufficientDataError, OverBudgetError, ValidationError,
)
from youtube_mcp.models import DurationBucket, Period, SourceCounts, TrendPoint
from youtube_mcp.providers.base import LIBRARY_READ_COST
from youtube_mcp.providers.fixture import FixtureProvider
from youtube_mcp.quota.ledger import QuotaLedger
from youtube_mcp.quota.manager import QuotaManager
from youtube_mcp.services.analysis import AnalysisService

UC1, UC2, UC3 = (f"UC{'0' * 21}{i}" for i in (1, 2, 3))
JAN = Period(date(2026, 1, 1), date(2026, 1, 31))
FEB = Period(date(2026, 2, 1), date(2026, 2, 28))


def service(provider, **limits):
    return AnalysisService(provider, QuotaManager(QuotaLedger(), **limits))


def test_overall_summary(fixture_provider):
    report = service(fixture_provider).analyse()
    overall = report.overall
    assert overall.period is None
    assert overall.totals == SourceCounts(likes=4, subscriptions=2, playlist_items=3)
    channels = [(e.key, e.label, e.distinct_items, e.sources) for e in overall.top_channels]
    assert channels == [
        (UC1, "Synthetic classroom", 4, SourceCounts(1, 1, 2)),
        (UC3, "Synthetic kitchen", 3, SourceCounts(1, 1, 1)),
        (UC2, "Synthetic hidden-count channel", 2, SourceCounts(2, 0, 0)),
    ]
    categories = [(e.key, e.label, e.distinct_items) for e in overall.top_categories]
    assert categories == [("27", "Education", 4), ("26", "Howto & Style", 2),
                          ("22", "People & Blogs", 1)]
    assert overall.duration_buckets == DurationBucket(2, 3, 1, 1)


def test_trend_is_chronological_with_unknown_bucket_last(fixture_provider):
    trend = service(fixture_provider).analyse().overall.trend
    assert trend == (
        TrendPoint("2025-10", SourceCounts(0, 1, 0)),
        TrendPoint("2026-01", SourceCounts(1, 0, 1)),
        TrendPoint("2026-02", SourceCounts(1, 0, 1)),
        TrendPoint("2026-03", SourceCounts(1, 0, 0)),
        TrendPoint(None, SourceCounts(1, 1, 1)),
    )


def test_periods_exclude_untimestamped_items_and_compare(fixture_provider):
    report = service(fixture_provider).analyse([JAN, FEB])
    jan, feb = report.periods
    assert (jan.period, feb.period) == (JAN, FEB)
    assert jan.totals == SourceCounts(1, 0, 1) and feb.totals == SourceCounts(1, 0, 1)
    assert jan.trend[-1] == TrendPoint(None, SourceCounts(0, 0, 0))
    assert report.comparison.startswith(
        "Period 2 (2026-02-01 to 2026-02-28) compared with period 1 (2026-01-01 to 2026-01-31): "
        "likes +0 (1 -> 1), subscriptions +0 (0 -> 0), playlist items +0 (1 -> 1).")
    assert "Top channel changed from Synthetic classroom to Synthetic kitchen." in report.comparison


def test_one_period_has_no_comparison(fixture_provider):
    report = service(fixture_provider).analyse([JAN])
    assert len(report.periods) == 1 and report.comparison is None


def test_definition_states_data_used(fixture_provider):
    definition = service(fixture_provider).analyse().definition
    for phrase in ("liked videos", "subscriptions", "playlists", "Watch history is never used",
                   "unknown", "under 4 minutes", "over 20 minutes"):
        assert phrase in definition


def test_only_library_and_category_reads(fixture_provider):
    service(fixture_provider).analyse()
    assert [c[0] for c in fixture_provider.calls] == ["auth_status", "get_library", "get_categories"]


def test_deterministic(fixture_provider):
    assert service(fixture_provider).analyse([JAN, FEB]) == service(
        FixtureProvider(fixture_provider.data)).analyse([JAN, FEB])


@pytest.mark.parametrize("periods", [
    [JAN, FEB, JAN],
    [Period(date(2026, 2, 1), date(2026, 1, 1))],
])
def test_invalid_periods_make_no_provider_call(fixture_provider, periods):
    with pytest.raises(ValidationError):
        service(fixture_provider).analyse(periods)
    assert fixture_provider.calls == []


def test_unauthorised_user_gets_auth_required(fixture_provider):
    fixture_provider.sign_out()
    fixture_provider.calls.clear()
    with pytest.raises(AuthRequiredError):
        service(fixture_provider).analyse()
    assert [c[0] for c in fixture_provider.calls] == ["auth_status"]


def test_empty_library_is_insufficient_data():
    with pytest.raises(InsufficientDataError):
        service(FixtureProvider({"library": {}})).analyse()


def test_over_budget_makes_zero_provider_calls(fixture_provider):
    with pytest.raises(OverBudgetError):
        service(fixture_provider, general=LIBRARY_READ_COST).analyse()
    assert fixture_provider.calls == []
