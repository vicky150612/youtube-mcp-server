"""Shared pytest fixtures and test-layer markers.

Tests stay deterministic and offline: they use synthetic fixtures in
``tests/fixtures/`` and a fake clock, never live YouTube calls or real time.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from youtube_mcp.providers.fixture import FixtureProvider

TESTS_DIR = Path(__file__).parent
FIXTURES_DIR = TESTS_DIR / "fixtures"
LAYERS = ("unit", "integration", "e2e")


class FakeClock:
    """Implements ``youtube_mcp.clock.Clock`` with manually controlled time."""

    def __init__(self, start: datetime = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)):
        if start.tzinfo is None:
            raise ValueError("FakeClock needs a timezone-aware start time.")
        self.value = start

    def now(self) -> datetime:
        return self.value

    def advance(self, delta: timedelta = timedelta(0), **kwargs: float) -> datetime:
        """Move time forward, e.g. ``clock.advance(hours=25)``; returns the new time."""
        self.value += delta + timedelta(**kwargs)
        return self.value


def pytest_collection_modifyitems(config, items):
    """Mark each test ``unit``, ``integration`` or ``e2e`` from its directory."""
    for item in items:
        parts = Path(item.path).relative_to(TESTS_DIR).parts
        if parts and parts[0] in LAYERS:
            item.add_marker(parts[0])


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES_DIR


@pytest.fixture
def fake_clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def fixture_provider() -> FixtureProvider:
    """A fresh FixtureProvider over the synthetic ``provider.json`` dataset."""
    return FixtureProvider.from_json(FIXTURES_DIR / "provider.json")
