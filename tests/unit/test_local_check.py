"""SK-04 local-check: five reported steps, and a broken step is reported as FAIL."""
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


def fake_command(fail=()):
    def command(args, timeout=None):
        name = "build" if "build" in args else "pytest"
        return (name not in fail), f"{name} ran"
    return command


def fake_server(start_ok=True, invoke_ok=True):
    async def server(fixtures, start, invoke):
        if not start_ok:
            start.status, start.detail = "FAIL", "server did not start"
            invoke.detail = "skipped: server did not start"
            return
        start.status = "PASS"
        invoke.status = "PASS" if invoke_ok else "FAIL"
    return server


def statuses(report):
    return [step.status for step in report.steps]


def test_all_steps_pass_and_report_lists_five_steps(local_check):
    report = local_check.check(command=fake_command(), server=fake_server())
    assert statuses(report) == ["PASS"] * 4 and report.passed
    text = local_check.render(report)
    for label in ("1. Build", "2. Automated tests", "3. Start local server",
                  "4. Invoke read-only tool", "5. Report"):
        assert label in text
    assert "PASS  5. Report" in text


@pytest.mark.parametrize("fail", ["build", "pytest"])
def test_broken_command_step_is_fail_and_later_steps_still_run(local_check, fail):
    report = local_check.check(command=fake_command(fail={fail}), server=fake_server())
    expected = ["FAIL", "PASS"] if fail == "build" else ["PASS", "FAIL"]
    assert statuses(report) == expected + ["PASS", "PASS"]
    assert not report.passed
    assert "FAIL  5. Report" in local_check.render(report)


def test_server_that_does_not_start_fails_step_3_and_skips_step_4(local_check):
    report = local_check.check(command=fake_command(), server=fake_server(start_ok=False))
    assert statuses(report) == ["PASS", "PASS", "FAIL", "SKIP"]


def test_failed_tool_call_fails_step_4(local_check):
    report = local_check.check(command=fake_command(), server=fake_server(invoke_ok=False))
    assert statuses(report)[3] == "FAIL" and not report.passed


def test_skipped_tests_never_count_as_a_pass(local_check):
    report = local_check.check(skip_tests=True, command=fake_command(), server=fake_server())
    assert statuses(report)[1] == "SKIP" and not report.passed
