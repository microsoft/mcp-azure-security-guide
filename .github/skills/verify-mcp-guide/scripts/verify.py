"""Drive the MCP Azure Security Guide the way a reader does, and keep the proof.

    launch    build the site strictly from this checkout and serve it under its production base path
    doctor    read-only check that the instance is up, ours, current, and drivable
    drive     run feature journeys in Chromium and record every step
    snap      save a screenshot and an ARIA snapshot of one page
    cleanup   stop the server and delete the instance folder; the evidence stays

Run it with the Python that has requirements-docs.txt and tools/verify/requirements.txt installed.
Evidence goes to test-results/verify/<run>/ and instance files to test-results/verify-instances/<run>/.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tests" / "e2e"))

from playwright.sync_api import Error as PlaywrightError  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

import journeys  # noqa: E402
import siteserver  # noqa: E402
from conftest import new_tab  # noqa: E402

EVIDENCE = REPO / "test-results" / "verify"
INSTANCES = REPO / "test-results" / "verify-instances"
# Everything the build reads from the checkout. A change to any of them after launch makes the instance stale.
SOURCES = ("properdocs.yml", "requirements-docs.txt", "docs", "overrides", "hooks", "schema", "icons")
READY = re.compile(re.escape(siteserver.LIGHTHOUSE_READY_TEXT) + r" (http://\S+)")
BREAKAWAY_FROM_JOB = 0x01000000


@dataclass
class Instance:
    run: str
    pid: int
    site: str
    head: str
    fingerprint: str
    url: str = ""

    @property
    def folder(self) -> Path:
        return INSTANCES / self.run

    @property
    def evidence(self) -> Path:
        return EVIDENCE / self.run

    def save(self) -> None:
        temp = self.folder / "instance.json.tmp"
        temp.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        temp.replace(self.folder / "instance.json")


@dataclass
class Check:
    name: str
    ok: bool
    detail: str


def git(*args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, check=True).stdout


def fingerprint() -> str:
    """A hash of the build's sources as they are now: HEAD, uncommitted changes, and untracked files."""
    digest = hashlib.sha256(git("rev-parse", "HEAD"))
    digest.update(git("diff", "HEAD", "--binary", "--", *SOURCES))
    for name in git("ls-files", "--others", "--exclude-standard", "-z", "--", *SOURCES).split(b"\0"):
        if name:
            digest.update(name + b"\0" + (REPO / name.decode()).read_bytes())
    return digest.hexdigest()


def rel(path: Path | str) -> str:
    return os.path.relpath(path, REPO)


def command_line(pid: int) -> str | None:
    """The command line of a running process, or None when no process has this PID."""
    if os.name == "nt":
        query = f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}').CommandLine"
        command = ["powershell", "-NoProfile", "-NonInteractive", "-Command", query]
    else:
        command = ["ps", "-ww", "-o", "command=", "-p", str(pid)]
    output = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return output.strip() or None


def owns(instance: Instance, command: str) -> bool:
    """The process is the siteserver.py that this run started for its own build."""
    return "siteserver.py" in command and instance.site in command


def start_server(instance: Instance, port: int) -> subprocess.Popen:
    """tests/e2e/siteserver.py, detached so that it outlives this command and the shell that ran it."""
    command = [sys.executable, str(REPO / "tests" / "e2e" / "siteserver.py"), instance.site, "--port", str(port)]
    log = open(instance.folder / "server.log", "w", encoding="utf-8")
    options = {"cwd": REPO, "stdin": subprocess.DEVNULL, "stdout": log, "stderr": subprocess.STDOUT}
    if os.name != "nt":
        return subprocess.Popen(command, start_new_session=True, **options)
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    try:
        return subprocess.Popen(command, creationflags=flags | BREAKAWAY_FROM_JOB, **options)
    except OSError:
        # The shell's job object forbids breakaway, so the server ends when that job does.
        return subprocess.Popen(command, creationflags=flags, **options)


def wait_until_ready(instance: Instance, server: subprocess.Popen, timeout: float = 30) -> str:
    """The URL from the server's ready line, or "" when the server exits or stays silent."""
    log = instance.folder / "server.log"
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and server.poll() is None:
        match = READY.search(log.read_text(encoding="utf-8", errors="replace"))
        if match:
            return match[1]
        time.sleep(0.2)
    return ""


def diagnose(instance: Instance) -> list[Check]:
    checks = []
    command = command_line(instance.pid)
    if command is None:
        checks.append(Check("server process", False, f"PID {instance.pid} is not running. Run cleanup, then launch."))
    elif not owns(instance, command):
        checks.append(Check("server process", False, f"PID {instance.pid} runs another program: {command[:120]}"))
    else:
        checks.append(Check("server process", True, f"PID {instance.pid} runs siteserver.py for {rel(instance.site)}"))

    index = Path(instance.site) / "index.html"
    try:
        with urllib.request.urlopen(instance.url, timeout=5) as response:
            status, body = response.status, response.read()
    except (OSError, ValueError) as error:
        checks.append(Check("serves this build", False, f"{instance.url or 'the URL'} does not answer: {error}"))
    else:
        ok = status == 200 and index.is_file() and body == index.read_bytes()
        detail = "with this run's home page" if ok else "with a page that is not this run's home page"
        checks.append(Check("serves this build", ok, f"{instance.url} answers {status} {detail}"))

    if fingerprint() == instance.fingerprint:
        checks.append(Check("build is current", True, f"the build matches this checkout at {instance.head}"))
    else:
        changed = "docs, overrides, hooks, schema, icons, properdocs.yml, or requirements-docs.txt changed since launch"
        checks.append(Check("build is current", False, f"{changed}. Run cleanup, then launch."))

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            version = browser.version
            browser.close()
    except PlaywrightError as error:
        reason = str(error).splitlines()[0]
        checks.append(Check("Chromium", False, f"{reason}. Run: python -m playwright install chromium"))
    else:
        checks.append(Check("Chromium", True, f"Playwright launches Chromium {version}"))
    return checks


def report(checks: list[Check]) -> bool:
    for check in checks:
        print(f"{'PASS' if check.ok else 'FAIL'}  {check.name:<18}{check.detail}")
    return all(check.ok for check in checks)


def checked(instance: Instance) -> bool:
    """Run the doctor before driving, and log its result with the evidence."""
    checks = diagnose(instance)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    lines = "".join(f"{stamp}  {'PASS' if check.ok else 'FAIL'}  {check.name}: {check.detail}\n" for check in checks)
    instance.evidence.mkdir(parents=True, exist_ok=True)
    with open(instance.evidence / "doctor.log", "a", encoding="utf-8") as log:
        log.write(lines)
    if report(checks):
        return True
    print("The doctor failed, so nothing was driven. Fix the FAIL lines above first.")
    return False


def load(state: Path) -> Instance:
    return Instance(**json.loads(state.read_text(encoding="utf-8")))


def pick(run: str | None) -> Instance:
    """The instance of the named run, or the only instance when no run is named."""
    states = sorted(INSTANCES.glob("*/instance.json"))
    runs = ", ".join(state.parent.name for state in states) or "none"
    if run:
        state = INSTANCES / run / "instance.json"
        if not state.is_file():
            sys.exit(f"Run {run} has no instance. Instances: {runs}.")
        return load(state)
    if len(states) == 1:
        return load(states[0])
    if not states:
        sys.exit("No instance is running. Start one with: verify.py launch")
    sys.exit(f"Several instances are running: {runs}. Name one with --run.")


def stop(instance: Instance) -> tuple[bool, str]:
    """Stop this run's server. True when it no longer runs, with a line that says what happened."""
    command = command_line(instance.pid)
    if command is None:
        return True, f"PID {instance.pid} had already exited."
    if not owns(instance, command):
        return True, f"PID {instance.pid} now runs another program, so it was left alone: {command[:120]}"
    os.kill(instance.pid, signal.SIGTERM)
    deadline = time.monotonic() + 15
    while command_line(instance.pid) is not None:
        if time.monotonic() > deadline:
            return False, f"PID {instance.pid} did not exit within 15 seconds. Stop it by PID, then rerun cleanup."
        time.sleep(0.5)
    try:
        urllib.request.urlopen(instance.url, timeout=2).close()
    except (OSError, ValueError):
        return True, f"Stopped PID {instance.pid}. {instance.url or 'Its URL'} no longer answers."
    return True, f"Stopped PID {instance.pid}, but {instance.url} still answers. Find the process on that port."


def launch(args: argparse.Namespace) -> int:
    run = time.strftime("%Y%m%d-%H%M%S")
    head = git("rev-parse", "--short", "HEAD").decode().strip()
    instance = Instance(run, 0, str(INSTANCES / run / "site"), head, fingerprint())
    instance.folder.mkdir(parents=True)
    instance.evidence.mkdir(parents=True, exist_ok=True)
    print(f"Run {run}: building the site strictly into {rel(instance.site)}", flush=True)
    build = [sys.executable, "-m", "properdocs", "build", "--strict", "-d", instance.site]
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    with open(instance.evidence / "build.log", "w", encoding="utf-8") as log:
        code = subprocess.run(build, cwd=REPO, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
    if code:
        shutil.rmtree(instance.folder)
        print((instance.evidence / "build.log").read_text(encoding="utf-8")[-3000:])
        print(f"The strict build failed with exit code {code}. Log: {rel(instance.evidence / 'build.log')}")
        return 1

    server = start_server(instance, args.port)
    instance.pid = server.pid
    instance.save()
    instance.url = wait_until_ready(instance, server)
    if not instance.url:
        print((instance.folder / "server.log").read_text(encoding="utf-8", errors="replace"))
        stopped, outcome = stop(instance)
        print(f"The server did not print its ready line. {outcome}")
        if stopped:
            shutil.rmtree(instance.folder, ignore_errors=True)
        return 1
    instance.save()
    (instance.evidence / "run.json").write_text(json.dumps(asdict(instance), indent=2), encoding="utf-8")

    ok = report(diagnose(instance))
    print(f"\nRun {run} serves {instance.url}")
    print(f"Evidence: {rel(instance.evidence)}")
    print(f"Next: verify.py drive <feature> --run {run}, then verify.py cleanup --run {run}")
    return 0 if ok else 1


def doctor(args: argparse.Namespace) -> int:
    instance = pick(args.run)
    print(f"Run {instance.run} at {instance.url or '(never became ready)'}")
    return 0 if report(diagnose(instance)) else 1


def drive(args: argparse.Namespace) -> int:
    instance = pick(args.run)
    if not checked(instance):
        return 2
    features = list(journeys.FEATURES) if "all" in args.features else args.features
    results = {}
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for feature in features:
            folder = instance.evidence / feature
            attempt = 1
            while folder.exists():
                attempt += 1
                folder = instance.evidence / f"{feature}-{attempt}"
            folder.mkdir(parents=True)
            print(f"\n== {feature}  evidence: {rel(folder)}", flush=True)
            context = f"Run {instance.run}, {instance.url}, built at {instance.head}"
            results[feature] = journeys.drive(feature, browser, instance.url, folder, context)
        browser.close()
    print()
    for feature, passed in results.items():
        print(f"{'PASS' if passed else 'FAIL'}  {feature}")
    return 0 if all(results.values()) else 1


def snap(args: argparse.Namespace) -> int:
    instance = pick(args.run)
    if not checked(instance):
        return 2
    folder = instance.evidence / "snaps"
    folder.mkdir(parents=True, exist_ok=True)
    stem = journeys.slug(args.name or f"{args.path} {args.width} {args.scheme}")
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        size = {"width": args.width, "height": args.height, "scheme": args.scheme}
        tab = new_tab(browser, instance.url, args.path, wait="networkidle", **size)
        tab.page.screenshot(path=folder / f"{stem}.png", full_page=args.full_page)
        (folder / f"{stem}.aria.yml").write_text(tab.page.locator(":root").aria_snapshot(), encoding="utf-8")
        browser.close()
    print(f"Saved {rel(folder / stem)}.png and .aria.yml")
    return 0


def cleanup(args: argparse.Namespace) -> int:
    if args.all:
        folders = sorted(path for path in INSTANCES.glob("*") if path.is_dir())
    elif args.run:
        folders = [INSTANCES / args.run] if (INSTANCES / args.run).is_dir() else []
    else:
        folders = [pick(None).folder] if any(INSTANCES.glob("*/instance.json")) else []
    if not folders:
        print("No instance to clean up.")
    code = 0
    for folder in folders:
        state = folder / "instance.json"
        stopped, outcome = stop(load(state)) if state.is_file() else (True, "No server was recorded for it.")
        print(f"{folder.name}: {outcome}")
        if not stopped:
            code = 1
            continue
        shutil.rmtree(folder)
        evidence = EVIDENCE / folder.name
        files = sum(path.is_file() for path in evidence.rglob("*"))
        print(f"Deleted {rel(folder)}. Evidence kept: {rel(evidence)} ({files} files)")
    return code


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Build, serve, drive, and clean up the guide for verification.")
    commands = parser.add_subparsers(dest="command", required=True)
    run_help = "run id that launch printed (default: the only instance)"

    command = commands.add_parser("launch", help="build strictly, serve, and run the doctor")
    command.add_argument("--port", type=int, default=0, help="port to serve on (default: a free port)")
    command.set_defaults(handler=launch)

    command = commands.add_parser("doctor", help="read-only health check of an instance")
    command.add_argument("--run", help=run_help)
    command.set_defaults(handler=doctor)

    command = commands.add_parser("drive", help="run feature journeys and record evidence")
    command.add_argument("features", nargs="+", choices=[*journeys.FEATURES, "all"], metavar="feature")
    command.add_argument("--run", help=run_help)
    command.set_defaults(handler=drive)

    command = commands.add_parser("snap", help="screenshot and ARIA snapshot of one page")
    command.add_argument("path", help="page path under the base path, such as / or /mcp/azure-services/")
    command.add_argument("--width", type=int, default=1280)
    command.add_argument("--height", type=int, default=800)
    command.add_argument("--scheme", choices=["light", "dark"], default="light")
    command.add_argument("--full-page", action="store_true")
    command.add_argument("--name", help="file name stem (default: from the path, width, and scheme)")
    command.add_argument("--run", help=run_help)
    command.set_defaults(handler=snap)

    command = commands.add_parser("cleanup", help="stop the server and delete the instance; keep the evidence")
    command.add_argument("--run", help=run_help)
    command.add_argument("--all", action="store_true", help="every instance in this checkout")
    command.set_defaults(handler=cleanup)

    args = parser.parse_args()
    return args.handler(args)


if __name__ == "__main__":
    sys.exit(main())
