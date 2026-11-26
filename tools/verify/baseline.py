"""Record the content baseline of a built site.

Writes two files to tests/baseline:
- anchors.txt: every page URL path, every heading id as path#id, and every site anchor that a
  Markdown file in docs/, README.md, or skills/ links to. One entry per line, sorted.
- sentences.jsonl: one {"page", "sentence"} record per normalized main-content sentence.

Usage: python tools/verify/baseline.py SITE_DIR [--out tests/baseline]
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from urllib.parse import unquote

import sitecheck

# The target of a Markdown inline link or image, a reference definition, or an HTML href.
LINK_TARGET = re.compile(r"\]\(\s*<?([^\s)>]+)|^\s*\[[^\]]+\]:\s*<?([^\s>]+)|\bhref=[\"']([^\"']+)", re.M)
SITE_LINK = re.compile(re.escape(sitecheck.SITE_URL) + r"[^\s)\"'<>\]]*")


def markdown_files() -> list[Path]:
    repo = sitecheck.REPO
    return sorted([*sitecheck.DOCS.rglob("*.md"), repo / "README.md", *(repo / "skills").rglob("*.md")])


def page_path(md: Path) -> str:
    """URL path of a docs page: docs/index.md is "/" and docs/mcp/mcp01.md is "/mcp/mcp01/"."""
    stem = md.relative_to(sitecheck.DOCS).with_suffix("").as_posix()
    return "/" + (stem.removesuffix("index") if stem == "index" or stem.endswith("/index") else stem + "/")


def anchor(path: str, fragment: str) -> str:
    return f"{path}#{unquote(fragment)}" if fragment else path


def linked_anchors() -> set[str]:
    """Site pages and anchors that Markdown files link to, by absolute site URL or, in docs/, by relative .md link."""
    anchors = set()
    for md in markdown_files():
        text = md.read_text(encoding="utf-8")
        for match in SITE_LINK.finditer(text):
            target, _, fragment = match.group().removeprefix(sitecheck.SITE_URL).partition("#")
            anchors.add(anchor("/" + unquote(target.partition("?")[0]), fragment))
        if not md.is_relative_to(sitecheck.DOCS):
            continue
        for match in LINK_TARGET.finditer(text):
            target, _, fragment = next(group for group in match.groups() if group).partition("#")
            if not target:
                linked = md
            elif target.endswith(".md") and "://" not in target and not target.startswith("/"):
                linked = (md.parent / unquote(target)).resolve()
            else:
                continue
            if linked.is_relative_to(sitecheck.DOCS):
                anchors.add(anchor(page_path(linked), fragment))
    return anchors


def main() -> None:
    parser = argparse.ArgumentParser(description="Write anchors.txt and sentences.jsonl from a built site.")
    parser.add_argument("site", type=Path, help="built site directory")
    parser.add_argument("--out", type=Path, default=sitecheck.BASELINE, help="output directory")
    args = parser.parse_args()

    pages = sitecheck.pages(args.site)
    anchors = linked_anchors()
    records = []
    for path, html in pages.items():
        anchors.add(path)
        anchors.update(f"{path}#{heading_id}" for heading_id in sitecheck.heading_ids(html))
        records.extend({"page": path, "sentence": sentence} for sentence in sitecheck.sentences(html))

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "anchors.txt").write_text("".join(f"{a}\n" for a in sorted(anchors)), encoding="utf-8", newline="\n")
    (args.out / "sentences.jsonl").write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records), encoding="utf-8", newline="\n"
    )
    print(f"Wrote {len(anchors)} anchors and {len(records)} sentences from {len(pages)} pages to {args.out}")


if __name__ == "__main__":
    main()
