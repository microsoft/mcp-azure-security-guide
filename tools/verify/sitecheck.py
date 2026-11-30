"""URL paths are relative to the site root and start with a slash. "/" is the home page and
"/mcp/mcp03-tool-poisoning/" is a risk page.
"""

from __future__ import annotations

import functools
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from selectolax.lexbor import LexborHTMLParser, LexborNode

# Page text holds characters, such as emoji, that a Windows console code page cannot print.
sys.stdout.reconfigure(errors="backslashreplace")

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
BASELINE = REPO / "tests" / "baseline"
SITE_URL = "https://microsoft.github.io/mcp-azure-security-guide/"
SITE_BASE_PATH = urlsplit(SITE_URL).path

CONTENT_SELECTOR = "article .typography"
SKIPPED_TAGS = frozenset({"script", "style", "noscript", "template", "svg"})
PERMALINK_CLASS = "headerlink"
INLINE_TAGS = frozenset(
    "a abbr b bdi bdo cite code data del dfn em i img ins kbd mark q s samp small span strong sub sup time u var wbr"
    .split()
)
ABBREVIATIONS = frozenset({"e.g.", "i.e.", "vs.", "etc.", "cf.", "approx."})
LIST_NUMBER = re.compile(r"\d+\.")
SENTENCE_END = re.compile(r"[.!?][\"')\]]*(?= )")
CHARACTER_FOLDS = str.maketrans(
    {
        **dict.fromkeys(
            "\N{LEFT SINGLE QUOTATION MARK}"
            "\N{RIGHT SINGLE QUOTATION MARK}"
            "\N{SINGLE LOW-9 QUOTATION MARK}"
            "\N{SINGLE HIGH-REVERSED-9 QUOTATION MARK}"
            "\N{PRIME}",
            "'",
        ),
        **dict.fromkeys(
            "\N{LEFT DOUBLE QUOTATION MARK}"
            "\N{RIGHT DOUBLE QUOTATION MARK}"
            "\N{DOUBLE LOW-9 QUOTATION MARK}"
            "\N{DOUBLE HIGH-REVERSED-9 QUOTATION MARK}"
            "\N{DOUBLE PRIME}"
            "\N{LEFT-POINTING DOUBLE ANGLE QUOTATION MARK}"
            "\N{RIGHT-POINTING DOUBLE ANGLE QUOTATION MARK}",
            '"',
        ),
        **dict.fromkeys(
            "\N{HYPHEN}"
            "\N{NON-BREAKING HYPHEN}"
            "\N{FIGURE DASH}"
            "\N{EN DASH}"
            "\N{EM DASH}"
            "\N{HORIZONTAL BAR}"
            "\N{MINUS SIGN}",
            "-",
        ),
        "\N{HORIZONTAL ELLIPSIS}": "...",
        **dict.fromkeys(
            "\N{PILCROW SIGN}"
            "\N{SOFT HYPHEN}"
            "\N{ZERO WIDTH SPACE}"
            "\N{ZERO WIDTH NON-JOINER}"
            "\N{ZERO WIDTH JOINER}"
            "\N{WORD JOINER}"
            "\N{ZERO WIDTH NO-BREAK SPACE}"
        ),
    }
)


class Unresolved(Exception):
    """A URL that does not lead to a file in the built site."""


@functools.cache
def parse(html: Path) -> LexborHTMLParser:
    return LexborHTMLParser(html.read_text(encoding="utf-8"))


def page_key(path: str) -> str:
    """File-name form of a URL path: "/mcp/mcp03-tool-poisoning/" is "mcp__mcp03-tool-poisoning", "/" is "index"."""
    return path.strip("/").replace("/", "__") or "index"


def url_path(source: str) -> str:
    stem = source.removesuffix(".md")
    return "/" + (stem.removesuffix("index") if stem.split("/")[-1] == "index" else stem + "/")


def pages(site: Path) -> dict[str, Path]:
    """Every built page by URL path, without 404.html and mkdocs-redirects stubs."""
    found = {
        "/" + html.relative_to(site).as_posix().removesuffix("index.html"): html
        for html in site.rglob("index.html")
        if redirect_target(html) is None
    }
    return dict(sorted(found.items()))


def redirect_target(html: Path) -> str | None:
    meta = parse(html).css_first('meta[http-equiv="refresh" i]')
    if meta is None:
        return None
    match = re.search(r"url=\s*['\"]?([^'\"\s>]+)", meta.attributes.get("content") or "", re.I)
    return match.group(1) if match else None


def resolve(site: Path, url: str) -> Path:
    """The file that a URL under SITE_URL serves, after following redirect stubs to their final target."""
    for _ in range(10):
        if not url.startswith(SITE_URL):
            raise Unresolved(f"{url} is outside {SITE_URL}")
        path = unquote(urlsplit(url).path).removeprefix(SITE_BASE_PATH)
        if path.startswith("/"):
            raise Unresolved(f"{url} has an empty path segment after {SITE_BASE_PATH}")
        file = site / path
        if file.is_dir():
            file /= "index.html"
        if not file.is_file():
            raise Unresolved(f"no file {file.relative_to(site).as_posix()}")
        target = redirect_target(file) if file.suffix == ".html" else None
        if target is None:
            return file
        url = urljoin(url, target)
    raise Unresolved(f"more than 10 redirects, last {url}")


def ids(html: Path) -> set[str]:
    return {node.attributes["id"] for node in parse(html).css("[id]")}


def content_root(html: Path) -> LexborNode:
    node = parse(html).css_first(CONTENT_SELECTOR)
    if node is None:
        raise ValueError(f"{html}: no element matches {CONTENT_SELECTOR}")
    return node


def heading_ids(html: Path) -> list[str]:
    headings = content_root(html).css("h1[id], h2[id], h3[id], h4[id], h5[id], h6[id]")
    return [heading.attributes["id"] for heading in headings]


def normalize(text: str) -> str:
    """Fold quotes, dashes, and ellipses to ASCII, drop permalink and invisible characters, collapse whitespace."""
    return " ".join(text.translate(CHARACTER_FOLDS).split())


def sentences(html: Path) -> list[str]:
    """Normalized sentences of the main content, in document order and without repeats.

    Every element that is not inline markup ends a unit, so paragraphs, headings, list items, table
    cells, and line breaks never merge. Each unit then splits into sentences. Code blocks split into lines.
    """
    units: list[str] = []
    buffer: list[str] = []
    _collect(content_root(html), buffer, units)
    _flush(buffer, units)
    return list(dict.fromkeys(units))


def _collect(node: LexborNode, buffer: list[str], units: list[str]) -> None:
    for child in node.iter(include_text=True):
        if child.is_text_node:
            buffer.append(child.text(deep=False))
        elif child.is_comment_node or child.tag in SKIPPED_TAGS or PERMALINK_CLASS in _classes(child):
            continue
        elif child.tag == "pre":
            _flush(buffer, units)
            units.extend(line for line in map(normalize, child.text().splitlines()) if line)
        elif child.tag in INLINE_TAGS:
            _collect(child, buffer, units)
        else:
            _flush(buffer, units)
            _collect(child, buffer, units)
            _flush(buffer, units)


def _flush(buffer: list[str], units: list[str]) -> None:
    text = normalize("".join(buffer))
    buffer.clear()
    start = 0
    for match in SENTENCE_END.finditer(text):
        last_word = text[start : match.end()].split()[-1].strip("(\"')]").lower()
        if last_word in ABBREVIATIONS or LIST_NUMBER.fullmatch(last_word):
            continue
        units.append(text[start : match.end()].strip())
        start = match.end()
    if text[start:].strip():
        units.append(text[start:].strip())


def _classes(node: LexborNode) -> list[str]:
    return (node.attributes.get("class") or "").split()
