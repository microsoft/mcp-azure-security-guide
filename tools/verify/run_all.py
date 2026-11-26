"""Build the site and run every static check against the build and the Markdown sources.

The build runs first, then CHECKS in order. A check that reads the built site runs only when the
strict build passes. An optional check whose script is absent is skipped, and a skip does not fail the
run. When GITHUB_STEP_SUMMARY is set, the result table is also appended to it as Markdown.

Usage: python tools/verify/run_all.py [--site DIR]
"""

from __future__ import annotations

import argparse
import contextlib
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import sitecheck

VERIFY = Path(__file__).resolve().parent
SITE = "{site}"  # Stands for the built site directory in a command.


@dataclass(frozen=True)
class Check:
    name: str
    command: tuple[str, ...]
    skip_without: Path | None = None  # The check is skipped when this file is absent.

    @property
    def needs_site(self) -> bool:
        return SITE in self.command


def verify(script: str, *args: str, optional: bool = False) -> Check:
    """A tools/verify script, named without its check_ prefix and .py suffix."""
    name = script.removeprefix("check_").removesuffix(".py")
    return Check(name, (sys.executable, str(VERIFY / script), *args), VERIFY / script if optional else None)


BUILD = Check("build", (sys.executable, "-m", "mkdocs", "build", "--strict", "--quiet", "-d", SITE))
CHECKS = (
    verify("check_anchors.py", SITE),
    verify("check_links.py", SITE),
    verify("check_parity.py", SITE),
    verify("check_images.py", SITE),
    verify("check_conformance.py", SITE),
    verify("check_snippets.py"),
    verify("check_contrast.py", optional=True),
    Check("hook tests", (sys.executable, "-m", "pytest", "tests/hook", "-q")),
    Check("diagram tests", ("node", "--test", "tools/diagrams/*.test.mjs")),
    Check("diagrams current", ("node", "tools/diagrams/build.mjs", "--check")),
)


def run(check: Check, site: Path) -> tuple[str, str]:
    """PASS or FAIL, or SKIP when the check's optional script is absent, and the reason when it did not pass."""
    if check.skip_without and not check.skip_without.is_file():
        return skip(check, f"{check.skip_without.relative_to(sitecheck.REPO).as_posix()} is absent")
    print(f"\n== {check.name}", flush=True)
    command = [str(site) if part == SITE else part for part in check.command]
    try:
        code = subprocess.run(command, cwd=sitecheck.REPO).returncode
    except FileNotFoundError:
        return "FAIL", f"{command[0]} is not on PATH"
    return ("PASS", "") if code == 0 else ("FAIL", f"exit code {code}")


def skip(check: Check, reason: str) -> tuple[str, str]:
    print(f"\n== {check.name}: skipped because {reason}", flush=True)
    return "SKIP", reason


def report(results: dict[str, tuple[str, str]]) -> None:
    width = max(map(len, results)) + 2
    print(f"\n{'Check':<{width}}Result")
    for name, (result, reason) in results.items():
        print(f"{name:<{width}}{result}  {reason}".rstrip())
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        rows = "".join(f"| {name} | {result} | {reason} |\n" for name, (result, reason) in results.items())
        with open(summary, "a", encoding="utf-8") as file:
            file.write(f"### Static checks\n\n| Check | Result | Reason |\n|---|---|---|\n{rows}\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the site and run every static check.")
    parser.add_argument("--site", type=Path, help="build into this directory and keep it (default: a temporary one)")
    args = parser.parse_args()

    scratch = sitecheck.REPO / ".scratch"
    scratch.mkdir(exist_ok=True)
    with contextlib.ExitStack() as stack:
        if args.site:
            site = args.site.resolve()
        else:
            site = Path(stack.enter_context(tempfile.TemporaryDirectory(prefix="verify-", dir=scratch))) / "site"
        results = {BUILD.name: run(BUILD, site)}
        built = results[BUILD.name][0] == "PASS"
        for check in CHECKS:
            results[check.name] = run(check, site) if built or not check.needs_site else skip(check, "the build failed")
    report(results)
    return 1 if any(result == "FAIL" for result, _ in results.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
