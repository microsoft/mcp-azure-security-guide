"""Search exclusions on ProperDocs search, which has neither of Material's: a page whose front matter sets
search: exclude: true, and an element that carries data-search-exclude, stay out of search/search_index.json.
"""

from __future__ import annotations

import json
import re
from collections.abc import Collection, Iterable
from pathlib import Path
from typing import Any

from properdocs.contrib.search.search_index import SearchIndex

from guide_lib import GuideError

EXCLUDED_START = re.compile(r"<([a-zA-Z][\w-]*)\b[^>]*?\sdata-search-exclude\b[^>]*>")


def excluded_by_front_matter(meta: dict[str, Any]) -> bool:
    return (meta.get("search") or {}).get("exclude") is True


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


def rewrite_index(path: Path, excluded_urls: Collection[str], reindexed: Iterable[Any]) -> None:
    """Drop the entries of excluded pages, and replace each reindexed page's entries, in place, with entries built
    the way the search plugin builds them. A reindexed page has the url, title, toc, and content of a Page."""
    data = json.loads(path.read_text(encoding="utf-8"))
    fresh: dict[str, list[dict]] = {}
    for page in reindexed:
        index = SearchIndex(**data["config"])
        index.add_entry_from_context(page)
        fresh[page.url] = json.loads(index.generate_search_index())["docs"]
    replaced = set(fresh)
    docs = []
    for doc in data["docs"]:
        url = doc["location"].partition("#")[0]
        if url in excluded_urls:
            continue
        if url in replaced:
            docs += fresh.pop(url, [])
            continue
        docs.append(doc)
    data["docs"] = docs
    path.write_text(json.dumps(data, sort_keys=True, separators=(",", ":"), default=str), encoding="utf-8")
