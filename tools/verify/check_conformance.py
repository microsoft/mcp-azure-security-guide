"""Check that every risk page follows the risk page template and that no page keeps a stub marker.

A risk page is a page whose front matter sets risk:. Its H2 headings must be exactly TEMPLATE, in order,
and every section needs content (a guide marker counts, a stub marker or a plain comment does not). Its
front matter must pass schema/page.schema.json and match docs/data/risks.yml, which must itself load. No
Markdown page under docs/ may keep a <!-- guide:stub --> marker outside code. Given a built site, the
section ids that older links use must also exist on every risk page.

Usage: python tools/verify/check_conformance.py [SITE_DIR] [--docs docs]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import material
from mkdocs.utils.meta import get_data

import sitecheck

sys.path.insert(0, str(sitecheck.REPO / "hooks"))
from guide_lib import GuideError  # noqa: E402
from guide_lib.data import front_matter_errors, load_guide  # noqa: E402
from guide_lib.source import MARKER, STUB, lines, stub_lines  # noqa: E402

TEMPLATE = (
    "Key takeaways",
    "Real-world scenario",
    "Understanding the risk",
    "The Azure solution",
    "Implement",
    "Detect and respond",
    "Review checklist",
    "Try it hands-on",
    "Next steps",
)
KEPT_IDS = ("understanding-the-risk", "the-azure-solution", "next-steps")
SCHEMA_DIR = sitecheck.REPO / "schema"
ICONS_DIR = Path(material.__file__).parent / "templates" / ".icons" / "material"
H2 = re.compile(r"^##[ \t]+(?P<title>.+?)(?:[ \t]*\{[^}]*\})?[ \t]*#*[ \t]*$")
COMMENT = re.compile(r"<!--.*?-->")


def sections(body: str) -> list[tuple[str, int]]:
    """(H2 title, number of content lines) for each H2 section, in order."""
    found: list[tuple[str, int]] = []
    for text, _, kind in lines(body):
        heading = H2.match(text) if kind == "heading" else None
        if heading:
            found.append((heading["title"], 0))
        elif found and has_content(text, kind):
            found[-1] = (found[-1][0], found[-1][1] + 1)
    return found


def has_content(text: str, kind: str) -> bool:
    if kind == "marker":
        return MARKER.match(text)["name"] != STUB
    if kind == "comment":
        return False
    return kind == "code" or bool(COMMENT.sub("", text).strip())


def template_problems(page: str, body: str) -> list[str]:
    found = sections(body)
    titles = tuple(title for title, _ in found)
    problems = []
    if titles != TEMPLATE:
        problems.append(f"{page}: H2 sections are {list(titles)}, expected {list(TEMPLATE)}")
    problems += [f"{page}: section {title!r} is empty" for title, count in found if count == 0]
    return problems


def page_url(page: str) -> str:
    """URL path of a built page: mcp/mcp03-tool-poisoning.md is /mcp/mcp03-tool-poisoning/, mcp/index.md is /mcp/."""
    stem = page.removesuffix(".md")
    return "/" + (stem.removesuffix("index") if stem.split("/")[-1] == "index" else stem + "/")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check risk pages against the template and find stub markers.")
    parser.add_argument("site", type=Path, nargs="?", help="built site directory; adds the section id check")
    parser.add_argument("--docs", type=Path, default=sitecheck.DOCS, help="Markdown source directory")
    args = parser.parse_args()

    failures: list[str] = []
    try:
        guide = load_guide(
            args.docs / "data",
            SCHEMA_DIR,
            page_exists=lambda path: (args.docs / path).is_file(),
            icon_exists=lambda name: (ICONS_DIR / f"{name}.svg").is_file(),
        )
    except GuideError as error:
        print(f"  {error}")
        print("FAIL: the data files do not load, so risk pages cannot be checked")
        return 1

    pages = sorted(path.relative_to(args.docs).as_posix() for path in args.docs.rglob("*.md"))
    built = sitecheck.pages(args.site) if args.site else {}
    risk_pages = 0
    for page in pages:
        text = (args.docs / page).read_text(encoding="utf-8-sig")
        failures += [f"{page}:{number}: <!-- guide:{STUB} --> is still in place" for number in stub_lines(text)]
        body, meta = get_data(text)
        if "risk" not in meta:
            continue
        risk_pages += 1
        failures += front_matter_errors(
            meta,
            page,
            guide,
            SCHEMA_DIR,
            page_exists=lambda path: (args.docs / path).is_file(),
            icon_exists=lambda name: (ICONS_DIR / f"{name}.svg").is_file(),
        )
        failures += template_problems(page, body)
        if args.site:
            html = built.get(page_url(page))
            if html is None:
                failures.append(f"{page}: no built page at {page_url(page)} in {args.site}")
            else:
                ids = sitecheck.ids(html)
                failures += [f"{page}: built page has no id {anchor!r}" for anchor in KEPT_IDS if anchor not in ids]

    for failure in failures:
        print(f"  {failure}")
    print(
        f"{'FAIL' if failures else 'PASS'}: {risk_pages} risk pages checked against the template, "
        f"{len(pages)} pages checked for stub markers, {len(failures)} problems"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
