"""Material's search behavior on ProperDocs search, which shadcn's search dialog uses.

ProperDocs indexes every page and every element, puts a space at every tag, and ranks a title word like any other
word. Material left out a page whose front matter sets search: exclude: true, an element that carries
data-search-exclude, and the permalink mark of each heading, ranked a title match and a whole-page match above a
section match, and applied a page's search: boost. After the build, SearchPlan rewrites search/search_index.json and
the search worker to do the same, keeps the text of a link or an abbreviation in its sentence, and puts the text of
each hover card in parentheses after its trigger, as print and Copy page show it.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from properdocs.contrib.search.search_index import SearchIndex

from guide_lib import GuideError

EXCLUDED_START = re.compile(r"<([a-zA-Z][\w-]*)\b[^>]*?\sdata-search-exclude\b[^>]*>")
# The toc extension's permalink in each heading, whose text is a pilcrow. ProperDocs indexes it as page text, so a
# whole page's result showed a pilcrow after each heading.
PERMALINK = re.compile(r'<a\b[^>]*\bclass="headerlink"[^>]*>[^<]*</a>')
# The tags of inline elements, whose text a reader reads as part of its sentence. ProperDocs' parser puts a space at
# every tag, so results showed "Tool Poisoning ." for a link before a period and "( SEP -2106)" for an abbreviation.
# Code blocks keep their tags, which split code into the words that search finds.
INLINE_TAG = re.compile(r"</?(?:a|abbr|b|cite|code|dfn|em|i|kbd|mark|q|s|samp|small|span|strong|time|u|var)\b[^>]*>")
CODE_BLOCK = re.compile(r"<pre\b.*?</pre>", re.S)
# A hover card (overrides/partials/guide/hovercard.html), the span tags that nest inside it, and in a status card the
# source link and the start of each note. ProperDocs indexed a card's text right after its trigger, so results read
# "Preview Checked 2026-11-26 · Source page" and spliced a term's expansion into its sentence.
CARD = re.compile(r'<span class="g-hovercard"[^>]*>')
SPAN_TAG = re.compile(r"<(/?)span\b[^>]*>")
CARD_SOURCE = re.compile(r'<span class="g-hovercard__source">.*?</span>', re.S)
CARD_NOTE = '<span class="g-hovercard__note">'
# Measured on the search tests' 53 queries: with these weights 52 find the right page first, as with Material,
# and the miss is the one Material had. Any title weight from 5 to 20 and page weight from 2 to 3 gives the same.
TITLE_BOOST = 10
PAGE_BOOST = 2
WORKER_FIELD = "this.field('title');"
WORKER_ADD = "this.add(doc);"
WORKER_JSON_LOAD = "data = JSON.parse(this.responseText);"
WORKER_XHR_LOAD = 'oReq.addEventListener("load", onJSONLoaded);'


def without_excluded_elements(html: str) -> str:
    """The HTML with every element that carries data-search-exclude removed, content and all."""
    kept, position = [], 0
    while start := EXCLUDED_START.search(html, position):
        kept.append(html[position : start.start()])
        tags = re.compile(rf"<(/?){start[1]}\b[^>]*>", re.I)
        depth, position = 1, start.end()
        while depth:
            tag = tags.search(html, position)
            if tag is None:
                raise GuideError(f"<{start[1]} data-search-exclude> has no closing tag")
            depth += -1 if tag[1] else 1
            position = tag.end()
    return "".join(kept) + html[position:]


def with_inline_text_joined(html: str) -> str:
    """The HTML without its inline elements' tags outside code blocks, so the text of each sentence is one run."""
    kept, position = [], 0
    for block in CODE_BLOCK.finditer(html):
        kept += [INLINE_TAG.sub("", html[position : block.start()]), block[0]]
        position = block.end()
    return "".join(kept) + INLINE_TAG.sub("", html[position:])


def with_cards_in_parentheses(html: str) -> str:
    """The HTML with each hover card's text in parentheses right after its trigger, as print.css prints it: a status
    card's checked date and each note after a semicolon, without the source link. The page keeps its cards."""
    kept, position = [], 0
    while card := CARD.search(html, position):
        depth, end = 1, card.end()
        while depth:
            tag = SPAN_TAG.search(html, end)
            if tag is None:
                raise GuideError("a hover card has no closing tag")
            depth += -1 if tag[1] else 1
            end = tag.end()
        body = CARD_SOURCE.sub("", html[card.end() : tag.start()]).replace(CARD_NOTE, CARD_NOTE + ";")
        kept += [html[position : card.start()], " (", body, ")"]
        position = end
    return "".join(kept) + html[position:]


@dataclass
class SearchPlan:
    """What the build learns about each page, by page URL, for the search index."""

    excluded: set[str] = field(default_factory=set)
    boosts: dict[str, float] = field(default_factory=dict)
    reindexed: dict[str, Any] = field(default_factory=dict)

    def add(self, page: Any) -> None:
        """Takes a page after the search plugin indexed it, with its final content."""
        search = page.meta.get("search") or {}
        if search.get("exclude") is True:
            self.excluded.add(page.url)
            return
        if "boost" in search:
            self.boosts[page.url] = float(search["boost"])
        content = PERMALINK.sub("", page.content)
        if "data-search-exclude" in content:
            content = without_excluded_elements(content)
        content = with_inline_text_joined(with_cards_in_parentheses(content))
        if content != page.content:
            self.reindexed[page.url] = SimpleNamespace(url=page.url, title=page.title, toc=page.toc, content=content)

    def apply(self, site_dir: Path) -> None:
        index, worker = site_dir / "search" / "search_index.json", site_dir / "search" / "worker.js"
        if not index.is_file():
            return
        data = json.loads(index.read_text(encoding="utf-8"))
        data["docs"] = self.docs(data)
        index.write_text(json.dumps(data, sort_keys=True, separators=(",", ":"), default=str), encoding="utf-8")
        text = worker.read_text(encoding="utf-8")
        missing = [
            marker for marker in (WORKER_FIELD, WORKER_ADD, WORKER_JSON_LOAD, WORKER_XHR_LOAD) if marker not in text
        ]
        if missing:
            raise GuideError(f"{worker} no longer has {', '.join(missing)}, so search cannot patch the worker")
        text = text.replace(WORKER_FIELD, f"this.field('title', {{boost: {TITLE_BOOST}}});")
        text = text.replace(WORKER_ADD, "this.add(doc, {boost: doc.boost || 1});")
        text = text.replace(
            WORKER_JSON_LOAD,
            "if (this.status && (this.status < 200 || this.status >= 300)) { postMessage({loadError: true}); return; } "
            + WORKER_JSON_LOAD,
        )
        text = text.replace(
            WORKER_XHR_LOAD,
            WORKER_XHR_LOAD
            + ' oReq.addEventListener("error", function () { postMessage({loadError: true}); });'
            + ' oReq.addEventListener("abort", function () { postMessage({loadError: true}); });',
        )
        worker.write_text(text, encoding="utf-8")
        # ProperDocs' search/main.js eagerly spawns the worker on every page view and attaches a keyup listener that
        # races with debounced search and writes "No results found" on empty input. Search instead loads on first
        # intent through overrides/templates/search.html and docs/javascripts/guide.js.
        main = site_dir / "search" / "main.js"
        if main.is_file():
            main.write_text("/* Search loads on first intent via guide.js. */\n", encoding="utf-8")

    def docs(self, data: dict) -> list[dict]:
        """The index entries without excluded pages, with each reindexed page's entries rebuilt in place the way
        the search plugin builds them, and with each entry's weight."""
        fresh = {}
        for url, page in self.reindexed.items():
            index = SearchIndex(**data["config"])
            index.add_entry_from_context(page)
            fresh[url] = json.loads(index.generate_search_index())["docs"]
        docs = []
        for doc in data["docs"]:
            url = doc["location"].partition("#")[0]
            if url in self.excluded:
                continue
            entries = fresh.pop(url, []) if url in self.reindexed else [doc]
            for entry in entries:
                boost = self.boosts.get(url, 1) * (1 if "#" in entry["location"] else PAGE_BOOST)
                docs.append({**entry, "boost": boost} if boost != 1 else entry)
        return docs
