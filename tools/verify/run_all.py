"""Build the site into a temporary directory under .scratch and run every check against it.

Usage: python tools/verify/run_all.py
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import sitecheck

CHECKS = ("check_anchors.py", "check_parity.py", "check_links.py", "check_images.py")


def main() -> int:
    scratch = sitecheck.REPO / ".scratch"
    scratch.mkdir(exist_ok=True)
    results = {}
    with tempfile.TemporaryDirectory(prefix="verify-", dir=scratch) as temp:
        site = Path(temp) / "site"
        build = [sys.executable, "-m", "mkdocs", "build", "--strict", "--quiet", "-d", str(site)]
        results["build"] = subprocess.run(build, cwd=sitecheck.REPO).returncode == 0
        if results["build"]:
            for check in CHECKS:
                print(f"\n== {check}", flush=True)
                command = [sys.executable, str(Path(__file__).with_name(check)), str(site)]
                results[check] = subprocess.run(command).returncode == 0

    print(f"\n{'Check':<20}Result")
    for name, passed in results.items():
        print(f"{name:<20}{'PASS' if passed else 'FAIL'}")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
