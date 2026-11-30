"""Check that every entry in tests/baseline/anchors.txt still resolves in a built site.

An entry resolves when its page exists, directly or through a mkdocs-redirects stub, and its id
exists in the final target page.

Usage: python tools/verify/check_anchors.py SITE_DIR [--baseline tests/baseline/anchors.txt]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import sitecheck


def main() -> int:
    parser = argparse.ArgumentParser(description="Check that every baseline URL and anchor resolves.")
    parser.add_argument("site", type=Path, help="built site directory")
    parser.add_argument("--baseline", type=Path, default=sitecheck.BASELINE / "anchors.txt")
    args = parser.parse_args()

    entries = [line for line in args.baseline.read_text(encoding="utf-8").splitlines() if line]
    failures = []
    for entry in entries:
        path, _, anchor = entry.partition("#")
        try:
            page = sitecheck.resolve(args.site, sitecheck.SITE_URL + path.removeprefix("/"))
        except sitecheck.Unresolved as error:
            failures.append(f"{entry}: {error}")
            continue
        if anchor and anchor not in sitecheck.ids(page):
            failures.append(f"{entry}: no id {anchor!r} in {page.relative_to(args.site).as_posix()}")

    for failure in failures:
        print(f"  {failure}")
    resolved = len(entries) - len(failures)
    print(f"{'FAIL' if failures else 'PASS'}: {resolved} of {len(entries)} baseline anchors resolve")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
