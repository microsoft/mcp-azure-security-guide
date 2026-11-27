"""Check that every internal link and #anchor in a built site resolves to a file and an id.

Links are the href and src attributes in every .html file, plus the targets in the data-json of
#guide-moved-anchors, where guide.js sends a reader who follows a moved anchor. Links to other sites are
not checked. A link with no scheme and no host is internal. GitHub Pages serves the site under the path
of SITE_URL, so an internal link such as "/assets/x.css" or "../../sherpa/" that leaves that path fails.

Usage: python tools/verify/check_links.py SITE_DIR
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

import sitecheck


def problem(site: Path, url: str) -> str | None:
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
                parts = urlsplit(link)
                if (parts.scheme or parts.netloc) and not url.startswith(sitecheck.SITE_URL):
                    continue
                checked += 1
                if reason := problem(args.site, url):
                    failures.append(f"{source}: {link} ({reason})")
        moved = sitecheck.parse(html).css_first("#guide-moved-anchors")
        targets = json.loads(moved.attributes["data-json"]) if moved is not None else {}
        for anchor, link in targets.items():
            checked += 1
            if reason := problem(args.site, urljoin(sitecheck.SITE_URL + source, link)):
                failures.append(f"{source}: moved anchor #{anchor} points to {link} ({reason})")

    for failure in failures:
        print(f"  {failure}")
    print(f"{'FAIL' if failures else 'PASS'}: {len(failures)} of {checked} internal links are broken")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
