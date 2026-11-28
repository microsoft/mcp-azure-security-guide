from __future__ import annotations

import re
from html import escape as escape_html
from html import unescape as unescape_html
from collections.abc import Callable, Mapping
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image
from markupsafe import Markup

from guide_lib import GuideError
from guide_lib.components import banner, hover_card_id
from guide_lib.context import Context
from guide_lib.source import Placeholder

H1 = re.compile(r"<h1\b[^>]*>.*?</h1>", re.S)
BLOCK = re.compile(r"<p>\s*(GUIDEBLOCK\d{6}Z)\s*</p>")
IMG = re.compile(r"<img\b[^>]*>")
ATTRIBUTE = re.compile(r"""\s([^\s"'<>/=]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s"'=<>`]+))?""")
NUMBER = re.compile(r"^\s*([0-9]*\.?[0-9]+)\s*(px)?\s*$")
TASK_ITEM = re.compile(r'(<li class="task-list-item">\s*<label class="task-list-control">\s*<input\b[^>]*?)(\s*/?>)(.*?)(?=</li>|<ul\b|<ol\b)', re.S)
TAG = re.compile(r"<[^>]+>")
# Markup tags, for tracking which elements an abbreviation sits in.
ELEMENT = re.compile(r"<(/?)([a-zA-Z][\w-]*)\b([^>]*)>")
ABBR = re.compile(r'<abbr title="([^"]*)">([^<]*)</abbr>')
# A hover card's trigger is a button, which cannot sit inside these, and a heading spells out its own terms.
NO_HOVER_CARD_IN = frozenset({"a", "button", "summary", "h1", "h2", "h3", "h4", "h5", "h6"})
# shadcn's hover_card extension writes [trigger]^[card] as a trigger span holding its card span, shown on :hover only.
THEME_HOVER_CARD = re.compile(
    r'<span class="hover-card-trigger">((?:(?!<span\b).)*?)<span class="hover-card">((?:(?!<span\b).)*?)</span></span>', re.S
)
# Tags become spaces so words in separate elements stay apart; these undo the spaces that leaves inside brackets
# and before punctuation, as after a link that ends a sentence.
SPACE_AFTER_OPENER = re.compile(r"([(\[])\s+")
SPACE_BEFORE_CLOSER = re.compile(r"\s+([,.;:!?)\]])")


def decorate(
    html: str, ctx: Context, placeholders: Mapping[str, Placeholder], asset: Callable[[str], Path | None]
) -> str:
    html = wrap_banner(html, ctx)
    html = fill(html, placeholders)
    html = hover_cards(html, ctx)
    html = size_images(html, asset)
    html = name_task_checkboxes(html)
    return add_moved_anchors(html, ctx)


def wrap_banner(html: str, ctx: Context) -> str:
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


def hover_cards(html: str, ctx: Context) -> str:
    """Turns each [trigger]^[card] of shadcn's hover_card extension, and the first use on the page of each
    abbreviation from docs/includes/abbreviations.md, into the guide's hover card, which the keyboard and a tap open
    too. Later uses of an abbreviation, and uses where a button cannot go, stay plain text."""

    def card(trigger: str, body: str) -> str:
        return ctx.render("hovercard.html", card={"id": hover_card_id(ctx), "trigger": Markup(trigger), "body": Markup(body)})

    html = THEME_HOVER_CARD.sub(lambda match: card(match[1], match[2]), html)
    if 'class="hover-card' in html:
        raise GuideError(
            "has a hover card that only a mouse can open: write it inline as [trigger]^[card text], "
            "without the /// hover-card block, nested markup, or square brackets in the card"
        )
    out, position, blocked, spans, seen = [], 0, 0, [], set()
    for tag in ELEMENT.finditer(html):
        if tag.start() < position:
            continue
        closing, name = tag[1] == "/", tag[2].lower()
        abbr = ABBR.match(html, tag.start()) if name == "abbr" and not closing else None
        if abbr:
            title, term = abbr.groups()
            first_free_use = not blocked and not any(spans) and term not in seen
            if first_free_use:
                seen.add(term)
            out += [html[position : tag.start()], card(term, title) if first_free_use else term]
            position = abbr.end()
        elif name in NO_HOVER_CARD_IN and not tag[3].rstrip().endswith("/"):
            blocked += -1 if closing else 1
        elif name == "span" and not closing:
            spans.append(" popover" in tag[3])
        elif name == "span" and spans:
            spans.pop()
    return "".join(out) + html[position:]


def name_task_checkboxes(html: str) -> str:
    """pymdownx.tasklist puts the item text outside the checkbox's label, so a screen reader would announce
    an unnamed checkbox.
    """

    def name(match: re.Match[str]) -> str:
        tag, close, rest = match.groups()
        if "aria-label" in tag:
            return match.group()
        text = " ".join(unescape_html(TAG.sub(" ", rest)).split())
        text = SPACE_BEFORE_CLOSER.sub(r"\1", SPACE_AFTER_OPENER.sub(r"\1", text))
        return f'{tag} aria-label="{escape_html(text)}"{close}{rest}'

    return TASK_ITEM.sub(name, html)


def size_images(html: str, asset: Callable[[str], Path | None]) -> str:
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
