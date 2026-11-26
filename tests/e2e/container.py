"""Run the browser tests inside the official Playwright container for the pinned Playwright version.

The visual tests make and compare their screenshots only there, so a local run and CI render the same
pixels. The image tag follows the playwright pin in tools/verify/requirements.txt. The repository is
mounted at /work, so the site must be inside it. Without --site, mkdocs on this machine builds the site
into test-results/e2e-site first. Every other argument goes to pytest. On a network that reaches PyPI
only through a mirror, set PIP_INDEX_URL. The container gets it and the proxy variables from this shell.

Usage: python tests/e2e/container.py [--site SITE_DIR] [pytest arguments]
Examples:
    python tests/e2e/container.py --site site
    python tests/e2e/container.py --site site -m visual --update-baselines
"""

from __future__ import annotations

import argparse
import re
import shlex
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REQUIREMENTS = (REPO / "tools" / "verify" / "requirements.txt").read_text(encoding="utf-8")
PLAYWRIGHT = re.search(r"^playwright==(\S+)", REQUIREMENTS, re.M)[1]
IMAGE = f"mcr.microsoft.com/playwright/python:v{PLAYWRIGHT}-noble"
INSTALL = "python -m pip install --quiet --root-user-action=ignore -r requirements-docs.txt -r tools/verify/requirements.txt"
PASSED_ENV = ("PIP_INDEX_URL", "PIP_EXTRA_INDEX_URL", "PIP_TRUSTED_HOST", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run tests/e2e inside the Playwright container.")
    parser.add_argument("--site", type=Path, help="built site inside the repository (default: build one)")
    args, pytest_args = parser.parse_known_args()
    site = (args.site or REPO / "test-results" / "e2e-site").resolve()
    if args.site is None:
        build = [sys.executable, "-m", "mkdocs", "build", "--quiet", "-d", str(site)]
        if subprocess.run(build, cwd=REPO).returncode:
            return 1
    if not site.is_relative_to(REPO):
        parser.error(f"{site} is outside {REPO}, which is the only folder the container sees")

    # pytest runs the whole suite unless the arguments name test files or tests.
    named = any((REPO / argument.split("::")[0]).exists() for argument in pytest_args)
    targets = [] if named else ["tests/e2e"]
    pytest = ["python", "-m", "pytest", *targets, "--site", site.relative_to(REPO).as_posix(), *pytest_args]
    docker = ["docker", "run", "--rm", "--init", "--ipc=host", "-e", "GUIDE_E2E_CONTAINER=1"]
    docker += [argument for name in PASSED_ENV for argument in ("-e", name)]
    # A named volume keeps pip's download cache between runs.
    docker += ["-v", "guide-e2e-pip-cache:/root/.cache/pip", "-v", f"{REPO}:/work", "-w", "/work"]
    docker += [IMAGE, "bash", "-c", f"{INSTALL} && {shlex.join(pytest)}"]
    print(f"Running in {IMAGE}: {shlex.join(pytest)}", flush=True)
    return subprocess.run(docker).returncode


if __name__ == "__main__":
    sys.exit(main())
