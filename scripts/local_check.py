"""local-check (SK-04): confirm the project works on this machine.

Runs the five steps from SDLC_and_Workflow.pdf section 3 and reports each one:

1. Build the project (sdist and wheel into a temporary directory).
2. Run the automated test suite.
3. Start the local MCP server in fixture mode (stdio handshake and tools/list).
4. Invoke one read-only fetch tool (get_video_details on fixture data).
5. Report PASS, FAIL or SKIP for every step and an overall result.

Fixture mode needs no Google credentials and uses no YouTube quota.

Usage: python scripts/local_check.py [--fixtures PATH] [--skip-tests]
Exit code 0 only when every step passed.
"""
import argparse
import asyncio
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field

STEP_TIMEOUT_S = 300
DEFAULT_FIXTURES = "tests/fixtures/provider.json"
READ_ONLY_TOOL = "get_video_details"
FIXTURE_VIDEO = "Fixture0001"


@dataclass
class Step:
    name: str
    status: str = "SKIP"  # PASS, FAIL or SKIP
    detail: str = ""
    seconds: float = 0.0


@dataclass
class Report:
    steps: list = field(default_factory=list)

    @property
    def passed(self):
        return all(step.status == "PASS" for step in self.steps)


def run_command(args, timeout=STEP_TIMEOUT_S):
    """Run a Python subprocess and return (ok, detail)."""
    try:
        done = subprocess.run([sys.executable, *args], check=False, timeout=timeout,
                              capture_output=True, text=True)
    except subprocess.TimeoutExpired:
        return False, f"timed out after {timeout}s"
    output = (done.stdout + done.stderr).strip().splitlines()
    tail = output[-1] if output else ""
    return done.returncode == 0, f"exit {done.returncode}" + (f": {tail}" if tail else "")


async def server_steps(fixtures, start, invoke):
    """Start the fixture server once; fill in the start and invoke steps."""
    from mcp import Client, StdioServerParameters

    params = StdioServerParameters(
        command=sys.executable, args=["-m", "youtube_mcp.server", "--fixtures", fixtures])
    began = time.monotonic()
    try:
        async with asyncio.timeout(60), Client(params) as client:
            tools = await client.list_tools()
            names = sorted(tool.name for tool in tools.tools)
            if READ_ONLY_TOOL not in names:
                raise RuntimeError(f"{READ_ONLY_TOOL} not listed; tools: {names}")
            start.status, start.detail = "PASS", (
                f"protocol {client.protocol_version}, {len(names)} tools listed")
            start.seconds = time.monotonic() - began

            began = time.monotonic()
            result = await client.call_tool(READ_ONLY_TOOL, {"video_ref": FIXTURE_VIDEO})
            payload = result.structured_content or {}
            if result.is_error or not payload.get("ok"):
                raise RuntimeError(f"tool returned an error: {payload or result.content}")
            if payload["data"].get("video_id") != FIXTURE_VIDEO:
                raise RuntimeError(f"unexpected video: {payload['data'].get('video_id')}")
            invoke.status = "PASS"
            invoke.detail = f"{READ_ONLY_TOOL}({FIXTURE_VIDEO}) -> {payload['data'].get('title')!r}"
            invoke.seconds = time.monotonic() - began
    except BaseException as error:  # noqa: BLE001 - report every failure as FAIL
        if isinstance(error, KeyboardInterrupt):
            raise
        while isinstance(error, BaseExceptionGroup) and error.exceptions:
            error = error.exceptions[0]
        target = start if start.status != "PASS" else invoke
        target.status = "FAIL"
        target.detail = f"{type(error).__name__}: {error}"[:300]
        target.seconds = time.monotonic() - began
        if target is start:
            invoke.detail = "skipped: server did not start"


def check(fixtures=DEFAULT_FIXTURES, skip_tests=False, command=run_command, server=server_steps):
    report = Report()
    build, tests = Step("1. Build"), Step("2. Automated tests")
    start, invoke = Step("3. Start local server"), Step("4. Invoke read-only tool")
    report.steps += [build, tests, start, invoke]

    with tempfile.TemporaryDirectory() as outdir:
        began = time.monotonic()
        ok, build.detail = command(["-m", "build", "--outdir", outdir])
        build.status, build.seconds = ("PASS" if ok else "FAIL"), time.monotonic() - began

    if skip_tests:
        tests.detail = "skipped by --skip-tests"
    else:
        began = time.monotonic()
        ok, tests.detail = command(["-m", "pytest", "-q"])
        tests.status, tests.seconds = ("PASS" if ok else "FAIL"), time.monotonic() - began

    asyncio.run(server(fixtures, start, invoke))
    return report


def render(report):
    lines = ["", "local-check report", "------------------"]
    for step in report.steps:
        lines.append(f"{step.status:<4}  {step.name:<26} {step.seconds:6.1f}s  {step.detail}")
    passed = sum(step.status == "PASS" for step in report.steps)
    overall = "PASS" if report.passed else "FAIL"
    lines.append(f"{overall}  5. Report                   {passed}/{len(report.steps)} checks passed")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--fixtures", default=DEFAULT_FIXTURES,
                        help="fixture file for the local server (default: %(default)s)")
    parser.add_argument("--skip-tests", action="store_true",
                        help="skip step 2 (the run is then reported as FAIL overall)")
    args = parser.parse_args(argv)
    report = check(args.fixtures, args.skip_tests)
    print(render(report), flush=True)
    return 0 if report.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
