"""SK-04 local-check steps 3 and 4 against the real fixture-mode server."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def local_check():
    spec = importlib.util.spec_from_file_location("local_check", ROOT / "scripts" / "local_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_real_server_with_missing_fixtures_reports_fail(local_check):
    import asyncio
    start, invoke = local_check.Step("3"), local_check.Step("4")
    asyncio.run(local_check.server_steps("tests/fixtures/does-not-exist.json", start, invoke))
    assert (start.status, invoke.status) == ("FAIL", "SKIP")


def test_real_fixture_server_starts_and_tool_is_read_only(local_check):
    import asyncio
    start, invoke = local_check.Step("3"), local_check.Step("4")
    asyncio.run(local_check.server_steps(str(ROOT / "tests/fixtures/provider.json"), start, invoke))
    assert (start.status, invoke.status) == ("PASS", "PASS"), (start.detail, invoke.detail)
