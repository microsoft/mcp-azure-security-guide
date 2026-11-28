from __future__ import annotations

import re
from html import escape as escape_html
from html import unescape as unescape_html
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any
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
# A reader takes in one of these at a time, so a term spelled out anywhere in one needs no card there.
TERM_BLOCKS = frozenset({"p", "li", "dt", "dd", "td", "th", "caption", "figcaption", "h1", "h2", "h3", "h4", "h5", "h6"})
# Punctuation that must stay on the line of the card trigger it follows.
CLOSING_PUNCTUATION = re.compile(r"[)\].,;:!?]*")
BADGE = re.compile(r'<span class="g-badge\b')
SPAN_TAG = re.compile(r"<(/?)span\b[^>]*>")
SPAN_CLOSES = re.compile(r"(?:</span>)*")
WORD = re.compile(r"[\w-]+")
# An abbreviation's definition, as pymdownx.snippets appends them to every page.
TERM_LINE = re.compile(r"^\*\[([^\]]+)\]: (.+)$", re.M)
LINK = re.compile(r"(<a\b[^>]*>)(.*?)</a>", re.S)
# Marks a term's first use in link text while hover_cards reads the page; the marks go before it returns.
LINK_TERM = "\x00%s\x00"
LINK_TERMS = re.compile("\x00[^\x00]*\x00")
# A link, then the status badge whose card holds its checked date, up to the start of that date line.
CARD_AFTER_LINK = re.compile(
    r'</a>\s*<span class="g-badge\b[^>]*><button\b[^>]*>[^<]*</button>'
    r'<span class="g-hovercard" popover\b[^>]*><span class="g-hovercard__meta">'
)
# shadcn's hover_card extension writes [trigger]^[card] as a trigger span holding its card span, shown on :hover only.
THEME_HOVER_CARD = re.compile(
    r'<span class="hover-card-trigger">((?:(?!<span\b).)*?)<span class="hover-card">((?:(?!<span\b).)*?)</span></span>'
    rf"({CLOSING_PUNCTUATION.pattern})",
    re.S,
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
    too. A use in a block that spells the term out counts as its first use and stays plain text, as do later uses and
    uses where a button cannot go. A first use in link text passes the card to the next use outside a link; with no
    such use, the status card after the link spells the term out. A card keeps the closing punctuation after it on
    its line."""

    def card(trigger: str, body: str, tail: str) -> str:
        return ctx.render(
            "hovercard.html",
            card={"id": hover_card_id(ctx), "trigger": Markup(trigger), "body": Markup(body), "tail": Markup(tail)},
        )

    html = THEME_HOVER_CARD.sub(lambda match: card(match[1], match[2], match[3]), html)
    if 'class="hover-card' in html:
        raise GuideError(
            "has a hover card that only a mouse can open: write it inline as [trigger]^[card text], "
            "without the /// hover-card block, nested markup, or square brackets in the card"
        )
    html = _mark_terms_in_links(html, ctx.terms)
    blocks = _term_blocks(html)
    out, position, blocked, links, spans, seen = [], 0, 0, 0, [], set()
    # The terms whose first use on the page sits in link text, where no card can go, and no later use has a card yet.
    in_link_only: dict[str, str] = {}
    for tag in ELEMENT.finditer(html):
        if tag.start() < position:
            continue
        closing, name = tag[1] == "/", tag[2].lower()
        abbr = ABBR.match(html, tag.start()) if name == "abbr" and not closing else None
        if abbr:
            title, term = abbr.groups()
            block = max((span for span in blocks if span[0] <= tag.start() < span[1]), default=(0, 0))
            spelled_out = _spells_out(unescape_html(TAG.sub(" ", html[block[0] : block[1]])), term, unescape_html(title))
            first_free_use = not blocked and not any(spans) and term not in seen and not spelled_out
            first_use_in_link = links and term not in seen and term not in in_link_only and not spelled_out
            if first_use_in_link:
                in_link_only[term] = title
            if first_free_use:
                in_link_only.pop(term, None)
            if first_free_use or spelled_out:
                seen.add(term)
            tail = CLOSING_PUNCTUATION.match(html, abbr.end())[0] if first_free_use else ""
            use = card(term, title, tail) if first_free_use else term + (LINK_TERM % term if first_use_in_link else "")
            out += [html[position : tag.start()], use]
            position = abbr.end() + len(tail)
        elif name in NO_HOVER_CARD_IN and not tag[3].rstrip().endswith("/"):
            blocked += -1 if closing else 1
            links += (-1 if closing else 1) if name == "a" else 0
        elif name == "span" and not closing:
            spans.append(" popover" in tag[3])
        elif name == "span" and spans:
            spans.pop()
    return _badge_runs(_expand_in_next_card("".join(out) + html[position:], in_link_only))


def load_terms(config_dir: Path, snippets: Mapping[str, Any]) -> dict[str, str]:
    """The abbreviations that pymdownx.snippets appends to every page, by term, with each expansion as HTML."""
    terms = {}
    for name in snippets.get("auto_append", []):
        for base in snippets.get("base_path", ["."]):
            path = config_dir / base / name
            if path.is_file():
                terms |= {term: escape_html(title) for term, title in TERM_LINE.findall(path.read_text("utf-8"))}
    return terms


def _mark_terms_in_links(html: str, terms: Mapping[str, str]) -> str:
    """Marks each term in link text as an abbreviation, as the abbr extension does for Markdown links. The extension
    never sees the HTML of a token, such as a capability's name."""
    if not terms:
        return html
    word = re.compile(rf"\b({'|'.join(map(re.escape, sorted(terms, key=len, reverse=True)))})\b")

    def abbr(found: re.Match[str]) -> str:
        return f'<abbr title="{terms[found[1]]}">{found[1]}</abbr>'

    def mark(link: re.Match[str]) -> str:
        if "<abbr" in link[2]:
            return link[0]
        parts = re.split(r"(<[^>]+>)", link[2])
        return link[1] + "".join(part if part.startswith("<") else word.sub(abbr, part) for part in parts) + "</a>"

    return LINK.sub(mark, html)


def _expand_in_next_card(html: str, in_link_only: Mapping[str, str]) -> str:
    """Spells out each term that the page uses only in link text, where a tap must follow the link, in the status card
    right after that link, under its checked date. Every other link-term mark goes."""
    for term, title in in_link_only.items():
        mark = LINK_TERM % term
        found = CARD_AFTER_LINK.search(html, html.index(mark))
        if found is None or found.start() != html.index("</a>", html.index(mark)):
            raise GuideError(
                f"uses {term} only in link text, and no status card follows that link to spell it out; "
                f"use {term} outside the link too, or spell it out in the text"
            )
        depth = 1
        for close in SPAN_TAG.finditer(html, found.end()):
            depth += -1 if close[1] else 1
            if depth == 0:
                break
        line = f'<span class="g-hovercard__note"> {term}: {title}</span>'
        html = html[: close.end()] + line + html[close.end() :]
    return LINK_TERMS.sub("", html)


def _badge_runs(html: str) -> str:
    """Puts each status badge and the closing punctuation right after it in one unbreakable run, as hovercard.html does
    for a term. The punctuation moves inside the spans that close right after the badge, such as a capability's."""
    out, position = [], 0
    for badge in BADGE.finditer(html):
        if badge.start() < position:
            continue
        depth = 0
        for tag in SPAN_TAG.finditer(html, badge.start()):
            depth += -1 if tag[1] else 1
            if depth == 0:
                break
        closes = SPAN_CLOSES.match(html, tag.end())
        tail = CLOSING_PUNCTUATION.match(html, closes.end())[0]
        if not tail or "g-hovercard__trigger" not in html[badge.start() : tag.end()]:
            continue
        out += [html[position : badge.start()], '<span class="g-hovercard__run">', html[badge.start() : tag.end()], tail]
        out += ["</span>", closes[0]]
        position = closes.end() + len(tail)
    return "".join(out) + html[position:]


def _term_blocks(html: str) -> list[tuple[int, int]]:
    """The start and end of each element in TERM_BLOCKS."""
    found, opened = [], {}
    for tag in ELEMENT.finditer(html):
        name = tag[2].lower()
        if name not in TERM_BLOCKS:
            continue
        if tag[1] != "/":
            opened.setdefault(name, []).append(tag.start())
        elif opened.get(name):
            found.append((opened[name].pop(), tag.end()))
    return found


def _spells_out(text: str, term: str, expansion: str) -> bool:
    """Whether the text holds the expansion, or the term in brackets right after a word of the expansion, as in
    "On-Behalf-Of (OBO) flow" for "On-Behalf-Of OAuth 2.0 flow"."""
    text = SPACE_BEFORE_CLOSER.sub(r"\1", SPACE_AFTER_OPENER.sub(r"\1", " ".join(text.split()))).casefold()
    expansion = expansion.casefold()
    named = re.escape(f"({term.casefold()})")
    if expansion in re.sub(rf"\s*{named}", "", text):
        return True
    words = set(WORD.findall(expansion))
    return any(match[1] in words for match in re.finditer(rf"([\w-]+)\s*{named}", text))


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
