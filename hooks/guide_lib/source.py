"""Markdown side of the hook: expand [[kind:id]] tokens and <!-- guide:NAME --> markers, and scan pages.

Fenced code blocks, inline code spans, and HTML comments are never changed. A marker is an HTML comment
alone on its line; its indentation is kept, so a marker works inside an admonition or a content tab.

Rendered HTML cannot go through Markdown unharmed, so expand() leaves an alphanumeric placeholder in its
place and returns the HTML separately; decorate.fill() swaps it in after Markdown has run.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from guide_lib import GuideError
from guide_lib.components import MARKERS, TOKENS
from guide_lib.context import Context, PageInfo

Stash = Callable[[str, str, bool], str]

STUB = "stub"
"""<!-- guide:stub --> marks unfinished pages. Expansion keeps it; tools/verify/check_conformance.py reports it."""
WORDS_PER_MINUTE = 200
"""Reading speed for technical prose. Fenced code, comments, link targets, and HTML tags do not count."""

FENCE = re.compile(r"^[ \t]*(?P<fence>`{3,}|~{3,})(?P<info>.*)$")
MARKER = re.compile(
    r"^(?P<indent>[ \t]*)<!--[ \t]*guide:(?P<name>[a-z][a-z0-9-]*)(?:[ \t]+(?P<arg>[^\s>]+))?[ \t]*-->[ \t]*$"
)
GUIDE_COMMENT = re.compile(r"<!--\s*guide:")
TOKEN = re.compile(r"\[\[(?P<kind>[a-z]+):(?P<id>[^\[\]\s]*)\]\]")
HEADING = re.compile(r"^[ \t]*#{1,6}(?:[ \t]|$)")
H1 = re.compile(r"^#[ \t]+(?P<title>.+?)[ \t]*#*[ \t]*$")
CODE_OR_COMMENT = re.compile(r"<!--|`+")


@dataclass(frozen=True)
class Placeholder:
    html: str
    source: str
    """The token or marker that produced the HTML, for error messages."""
    block: bool


@dataclass(frozen=True)
class Expansion:
    markdown: str
    placeholders: dict[str, Placeholder]


def expand(markdown: str, ctx: Context) -> Expansion:
    """The page Markdown with every token and marker replaced. Unknown kinds, names, or ids raise GuideError."""
    placeholders: dict[str, Placeholder] = {}

    def stash(html: str, source: str, block: bool) -> str:
        key = f"GUIDE{'BLOCK' if block else 'INLINE'}{len(placeholders):06d}Z"
        placeholders[key] = Placeholder(html, source, block)
        return key

    out = []
    for text, ending, kind in lines(markdown):
        if kind == "code":
            out.append(text + ending)
        elif kind == "marker":
            out.append(_marker(MARKER.match(text), ctx, stash) + ending)
        else:
            out.append(_tokens(text, kind, ctx, stash) + ending)
    return Expansion("".join(out), placeholders)


def scan_page(meta: Mapping[str, Any], body: str) -> PageInfo:
    """Title, reading time, and marker names of one page, read from its front matter and Markdown."""
    hero = meta.get("hero")
    title = meta.get("title") or _first_h1(body) or (hero["title"] if isinstance(hero, dict) else None)
    markers = frozenset(MARKER.match(text)["name"] for text, _, kind in lines(body) if kind == "marker")
    return PageInfo(title=title, minutes=reading_minutes(body), markers=markers, tokens=page_tokens(body))


def page_tokens(body: str) -> frozenset[tuple[str, str]]:
    """(kind, id) of every [[kind:id]] token outside fenced code, inline code, and HTML comments."""
    found = set()
    for text, _, kind in lines(body):
        if kind in ("code", "marker"):
            continue
        pieces, _ = _segments(text, kind == "comment")
        for piece, protected in pieces:
            if not protected:
                found.update((match["kind"], match["id"]) for match in TOKEN.finditer(piece))
    return frozenset(found)


def reading_minutes(body: str) -> int:
    prose = "\n".join(text for text, _, kind in lines(body) if kind != "code")
    prose = re.sub(r"<!--.*?-->", " ", prose, flags=re.S)
    prose = re.sub(r"\]\([^)]*\)", "]", prose)
    prose = re.sub(r"<[^>]+>", " ", prose)
    words = sum(1 for word in prose.split() if any(character.isalnum() for character in word))
    return max(1, math.ceil(words / WORDS_PER_MINUTE))


def stub_lines(body: str) -> list[int]:
    """1-based numbers of the lines that hold a <!-- guide:stub --> marker outside code."""
    return [
        number
        for number, (text, _, kind) in enumerate(lines(body), start=1)
        if kind == "marker" and MARKER.match(text)["name"] == STUB
    ]


def _first_h1(body: str) -> str | None:
    """Plain text of the first ATX H1 outside code, without inline Markdown or a trailing attribute list."""
    for text, _, kind in lines(body):
        match = H1.match(text) if kind == "heading" else None
        if match:
            title = re.sub(r"\s*\{[^}]*\}$", "", match["title"])
            title = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", title)
            return re.sub(r"[`*]|__", "", title).strip()
    return None


def lines(markdown: str) -> Iterator[tuple[str, str, str]]:
    """(text, line ending, kind) per line. Kind is code, marker, heading, comment, or text.

    A backtick fence opens only when the rest of its line has no backtick, so ``` inline ``` stays inline.
    A comment line is inside a multi-line HTML comment that started on an earlier line.
    """
    fence = ""
    in_comment = False
    for line in markdown.splitlines(keepends=True):
        text = line.rstrip("\r\n")
        ending = line[len(text) :]
        if fence:
            stripped = text.strip()
            if stripped and set(stripped) == {fence[0]} and len(stripped) >= len(fence):
                fence = ""
            yield text, ending, "code"
            continue
        opening = None if in_comment else FENCE.match(text)
        if opening and not (opening["fence"][0] == "`" and "`" in opening["info"]):
            fence = opening["fence"]
            yield text, ending, "code"
            continue
        if not in_comment and MARKER.match(text):
            yield text, ending, "marker"
            continue
        kind = "comment" if in_comment else "heading" if HEADING.match(text) else "text"
        in_comment = _segments(text, in_comment)[1]
        yield text, ending, kind


def _segments(text: str, in_comment: bool) -> tuple[list[tuple[str, bool]], bool]:
    """Split a line into (piece, protected) where protected pieces are inline code or HTML comments.

    Returns the pieces and whether an HTML comment is still open at the end of the line.
    """
    pieces: list[tuple[str, bool]] = []
    position = 0
    while position < len(text):
        if in_comment:
            end = text.find("-->", position)
            if end < 0:
                pieces.append((text[position:], True))
                return pieces, True
            pieces.append((text[position : end + 3], True))
            position, in_comment = end + 3, False
            continue
        opener = CODE_OR_COMMENT.search(text, position)
        if opener is None:
            pieces.append((text[position:], False))
            break
        pieces.append((text[position : opener.start()], False))
        if opener.group() == "<!--":
            end = text.find("-->", opener.end())
            if end < 0:
                pieces.append((text[opener.start() :], True))
                return pieces, True
            pieces.append((text[opener.start() : end + 3], True))
            position = end + 3
            continue
        ticks = opener.group()
        closing = re.compile(rf"(?<!`){ticks}(?!`)").search(text, opener.end())
        if closing is None:
            pieces.append((ticks, False))
            position = opener.end()
        else:
            pieces.append((text[opener.start() : closing.end()], True))
            position = closing.end()
    return pieces, in_comment


def _tokens(text: str, kind: str, ctx: Context, stash: Stash) -> str:
    pieces, _ = _segments(text, in_comment=kind == "comment")
    out = []
    for piece, protected in pieces:
        if protected:
            if GUIDE_COMMENT.match(piece):
                raise GuideError(
                    f"{piece.strip()}: not a marker; write <!-- guide:NAME --> alone on its line, NAME in lowercase"
                )
            out.append(piece)
            continue
        out.append(TOKEN.sub(lambda match: _token(match, kind == "heading", ctx, stash), piece))
    return "".join(out)


def _token(match: re.Match[str], heading: bool, ctx: Context, stash: Stash) -> str:
    source = match.group()
    if heading:
        raise GuideError(f"{source}: tokens are not allowed in headings")
    render = TOKENS.get(match["kind"])
    if render is None:
        raise GuideError(f"{source}: unknown token kind {match['kind']!r}; use one of {', '.join(TOKENS)}")
    try:
        html = render(ctx, match["id"])
    except GuideError as error:
        raise GuideError(f"{source}: {error}") from None
    return stash(html, source, block=False)


def _marker(match: re.Match[str], ctx: Context, stash: Stash) -> str:
    source, indent, name, arg = match.group().strip(), match["indent"], match["name"], match["arg"]
    if name == STUB:
        return match.group()
    marker = MARKERS.get(name)
    if marker is None:
        raise GuideError(f"{source}: unknown marker {name!r}; use one of {', '.join(sorted([*MARKERS, STUB]))}")
    if arg is not None and not marker.takes_name:
        raise GuideError(f"{source}: this marker takes no name")
    try:
        output = marker.render(ctx, arg)
    except GuideError as error:
        raise GuideError(f"{source}: {error}") from None
    if marker.markdown:
        indented = [indent + line if line.strip() else "" for line in output.strip("\n").splitlines()]
        return "\n" + "\n".join(indented) + "\n"
    return f"\n{indent}{stash(output, source, block=True)}\n"
