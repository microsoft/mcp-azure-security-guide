"""Check that every internal link and #anchor in a built site resolves to a file and an id.

Links are the href and src attributes in every .html file. Links to other sites are not checked. GitHub
Pages serves the site under the path of SITE_URL, so a root-relative link such as "/assets/x.css" that
leaves that path fails.

Usage: python tools/verify/check_links.py SITE_DIR
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import sitecheck


def problem(site: Path, url: str) -> str | None:
    """Why a URL does not lead to an existing file and id in the built site, or None when it does."""
    try:
        target = sitecheck.resolve(site, url)
    except sitecheck.Unresolved as error:
        return str(error)
    fragment = unquote(urlsplit(url).fragment)
    if fragment and target.suffix == ".html" and fragment not in sitecheck.ids(target):
        return f"no id {fragment!r} in {target.relative_to(site).as_posix()}"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Check internal links and anchors in a built site.")
    parser.add_argument("site", type=Path, help="built site directory")
    args = parser.parse_args()

    failures, checked = [], 0
    for html in sorted(args.site.rglob("*.html")):
        source = html.relative_to(args.site).as_posix()
        for node in sitecheck.parse(html).css("[href], [src]"):
            for attribute in ("href", "src"):
                if attribute not in node.attributes:
                    continue
                link = (node.attributes[attribute] or "").strip()
                url = urljoin(sitecheck.SITE_URL + source, link)
                root_relative = link.startswith("/") and not link.startswith("//")
                if not url.startswith(sitecheck.SITE_URL) and not root_relative:
                    continue
                checked += 1
                if reason := problem(args.site, url):
                    failures.append(f"{source}: {link} ({reason})")

    for failure in failures:
        print(f"  {failure}")
    print(f"{'FAIL' if failures else 'PASS'}: {len(failures)} of {checked} internal links are broken")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
