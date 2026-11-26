"""HTML side of the hook: banner around the first h1, rendered components in place of placeholders,
real dimensions on content images, and hidden ids for anchors that moved to another page."""

from __future__ import annotations

import re
from html import escape as escape_html
from html import unescape as unescape_html
from collections.abc import Callable, Mapping
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

from guide_lib import GuideError
from guide_lib.components import banner
from guide_lib.context import Context
from guide_lib.source import Placeholder

H1 = re.compile(r"<h1\b[^>]*>.*?</h1>", re.S)
BLOCK = re.compile(r"<p>\s*(GUIDEBLOCK\d{6}Z)\s*</p>")
IMG = re.compile(r"<img\b[^>]*>")
ATTRIBUTE = re.compile(r"""\s([^\s"'<>/=]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s"'=<>`]+))?""")
NUMBER = re.compile(r"^\s*([0-9]*\.?[0-9]+)\s*(px)?\s*$")
TASK_ITEM = re.compile(r'(<li class="task-list-item">\s*<label class="task-list-control">\s*<input\b[^>]*?)(\s*/?>)(.*?)(?=</li>|<ul\b|<ol\b)', re.S)
TAG = re.compile(r"<[^>]+>")


def decorate(
    html: str, ctx: Context, placeholders: Mapping[str, Placeholder], asset: Callable[[str], Path | None]
) -> str:
    """The page HTML after Markdown, decorated. asset(src) returns the file an img src points to, or None."""
    html = wrap_banner(html, ctx)
    html = fill(html, placeholders)
    html = size_images(html, asset)
    html = name_task_checkboxes(html)
    return add_moved_anchors(html, ctx)


def wrap_banner(html: str, ctx: Context) -> str:
    """Wrap the first h1 in the banner. Pages without front matter, and the hero page, keep their h1 as is."""
    meta = ctx.page.meta
    if not meta or "hero" in meta:
        return html
    match = H1.search(html)
    if match is None:
        raise GuideError("has front matter but no h1 for the banner; start the page with '# Title'")
    if "risk" in meta:
        legacy = ctx.guide.risks[meta["risk"]]["legacy_coverage_slug"]
        if _has_id(html, legacy):
            raise GuideError(f"already has id {legacy!r}; remove the old coverage heading, the banner badge keeps that id")
    return html[: match.start()] + banner(ctx, match.group()) + html[match.end() :]


def fill(html: str, placeholders: Mapping[str, Placeholder]) -> str:
    """Swap each placeholder for its HTML. A block replaces the whole paragraph Markdown wrapped it in."""
    done = set()

    def block(match: re.Match[str]) -> str:
        if match[1] not in placeholders:
            return match.group()
        done.add(match[1])
        return placeholders[match[1]].html

    html = BLOCK.sub(block, html)
    for key, placeholder in placeholders.items():
        if key in done:
            continue
        if html.count(key) != 1:
            raise GuideError(
                f"{placeholder.source}: the Markdown output holds {html.count(key)} copies of its placeholder; "
                "use tokens in plain text, lists, tables, and admonitions only"
            )
        html = html.replace(key, placeholder.html)
    return html

def name_task_checkboxes(html: str) -> str:
    """Give each task list checkbox its item text as an accessible name.

    pymdownx.tasklist puts the item text outside the checkbox's label, so a screen reader would announce
    an unnamed checkbox.
    """

    def name(match: re.Match[str]) -> str:
        tag, close, rest = match.groups()
        if "aria-label" in tag:
            return match.group()
        text = " ".join(unescape_html(TAG.sub(" ", rest)).split())
        return f'{tag} aria-label="{escape_html(text)}"{close}{rest}'

    return TASK_ITEM.sub(name, html)


def size_images(html: str, asset: Callable[[str], Path | None]) -> str:
    """Add loading, decoding, width, and height to every img that lacks them. Sizes come from the file."""

    def size(match: re.Match[str]) -> str:
        tag = match.group()
        attributes = {name.lower(): value.strip("\"'") for name, value in ATTRIBUTE.findall(tag)}
        added = {"loading": "lazy", "decoding": "async"}
        if "width" not in attributes and "height" not in attributes:
            path = asset(attributes.get("src", ""))
            if path is not None:
                added["width"], added["height"] = map(str, image_size(path))
        extra = " ".join(f'{name}="{value}"' for name, value in added.items() if name not in attributes)
        if not extra:
            return tag
        body = tag[:-2] if tag.endswith("/>") else tag[:-1]
        closing = tag[len(body) :]
        return f"{body.rstrip()} {extra}{' ' if closing == '/>' else ''}{closing}"

    return IMG.sub(size, html)


def image_size(path: Path) -> tuple[int, int]:
    """(width, height) in CSS pixels: the viewBox for SVG, the pixel size for raster images."""
    if path.suffix.lower() != ".svg":
        with Image.open(path) as image:
            return image.size
    root = ElementTree.parse(path).getroot()
    box = root.get("viewBox")
    if box:
        width, height = (float(value) for value in box.replace(",", " ").split()[2:4])
    else:
        sizes = [NUMBER.match(root.get(name, "")) for name in ("width", "height")]
        if not all(sizes):
            raise GuideError(f"{path.name} has no viewBox and no width and height in pixels")
        width, height = (float(size[1]) for size in sizes)
    return round(width), round(height)


def _has_id(html: str, value: str) -> bool:
    return re.search(rf"""\sid=["']?{re.escape(value)}["'\s>]""", html) is not None


def add_moved_anchors(html: str, ctx: Context) -> str:
    """For each anchor moved away from this page, a hidden element with the old id and a redirect map."""
    moved = {
        old.partition("#")[2]: new
        for old, new in ctx.guide.moved_anchors.items()
        if old.partition("#")[0] == ctx.page.src_uri
    }
    if not moved:
        return html
    for anchor in moved:
        if _has_id(html, anchor):
            raise GuideError(f"moved_anchors.yml moves #{anchor} away, but this page still has that id")
    redirects = {anchor: ctx.page.link(*new.partition("#")[::2]) for anchor, new in moved.items()}
    return html + ctx.render("moved-anchors.html", redirects=redirects)
