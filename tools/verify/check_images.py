"""Check image weight under docs/ and the img markup in every built page.

Every image file under docs/ must be at most MAX_IMAGE_KIB, and all of them together at most
MAX_TOTAL_MIB. Every img in the main content of a built page needs real alt text, loading="lazy",
width, and height. The page weight table is information only.

Usage: python tools/verify/check_images.py SITE_DIR [--docs docs]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import urljoin, urlsplit

from selectolax.lexbor import LexborNode

import sitecheck

MAX_IMAGE_KIB = 200
MAX_TOTAL_MIB = 3
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".svg", ".bmp", ".ico")
# Alt text that is empty or only an id and a generic word, such as "MCP05 Scenario" or "Diagram".
GENERIC_ALT = re.compile(
    r"(?:[a-z]+-?\d+)?\s*(?:scenario|diagram|image|figure|screenshot|banner|picture|illustration)?", re.I
)


def is_image(path: Path) -> bool:
    """True for an image suffix, and for image content under another name such as mcp06-scenario.old."""
    if path.suffix.lower() in IMAGE_SUFFIXES:
        return True
    with path.open("rb") as file:
        head = file.read(12)
    return head.startswith((b"\x89PNG", b"\xff\xd8\xff", b"GIF8")) or head[8:12] == b"WEBP"


def kib(size: int) -> str:
    return f"{size / 1024:,.1f} KiB"


def img_problems(img: LexborNode) -> list[str]:
    alt = (img.attributes.get("alt") or "").strip()
    file = PurePosixPath(urlsplit(img.attributes.get("src") or "").path)
    problems = []
    if GENERIC_ALT.fullmatch(alt):
        problems.append(f"alt {alt!r} is empty or only an id")
    elif alt.lower() in {file.name.lower(), file.stem.lower()} or alt.lower().endswith(IMAGE_SUFFIXES):
        problems.append(f"alt {alt!r} is a file name")
    if img.attributes.get("loading") != "lazy":
        problems.append('no loading="lazy"')
    problems += [f"no {name}" for name in ("width", "height") if not (img.attributes.get(name) or "").isdigit()]
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="Check image weight and img markup.")
    parser.add_argument("site", type=Path, help="built site directory")
    parser.add_argument("--docs", type=Path, default=sitecheck.DOCS, help="directory that holds the image files")
    args = parser.parse_args()
    failures = []

    images = sorted((p for p in args.docs.rglob("*") if p.is_file() and is_image(p)), key=lambda p: -p.stat().st_size)
    total = sum(image.stat().st_size for image in images)
    print(f"Image files under {args.docs}: {len(images)} files, {kib(total)}")
    for image in images:
        name, size = image.relative_to(args.docs).as_posix(), image.stat().st_size
        over = size > MAX_IMAGE_KIB * 1024
        print(f"  {kib(size):>13}  {name}{'  over budget' if over else ''}")
        if over:
            failures.append(f"{name} is {kib(size)}, over {MAX_IMAGE_KIB} KiB")
    budget = MAX_TOTAL_MIB * 2**20
    if total > budget:
        over_by = (total - budget) / 2**20
        failures.append(f"images total {total / 2**20:.2f} MiB, {over_by:.2f} MiB over the {MAX_TOTAL_MIB} MiB budget")

    print("\nPage weight, HTML plus local content images on disk (no CSS, JS, or fonts):")
    for path, html in sitecheck.pages(args.site).items():
        files = set()
        for img in sitecheck.content_root(html).css("img"):
            src = img.attributes.get("src") or ""
            if problems := img_problems(img):
                failures.append(f"{path} img {src}: {', '.join(problems)}")
            url = urljoin(sitecheck.SITE_URL + path.removeprefix("/"), src)
            if url.startswith(sitecheck.SITE_URL):
                try:
                    files.add(sitecheck.resolve(args.site, url))
                except sitecheck.Unresolved:
                    pass  # check_links reports a broken src.
        weight = html.stat().st_size + sum(file.stat().st_size for file in files)
        print(f"  {kib(weight):>13}  {path}  (images: {len(files)})")

    if failures:
        print("\nProblems:")
    for failure in failures:
        print(f"  {failure}")
    print(f"{'FAIL' if failures else 'PASS'}: {len(failures)} image problems")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
