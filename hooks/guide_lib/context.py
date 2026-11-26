"""Shared types: what the hook knows about every page, and the context one page renders in."""

from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field
from itertools import count
from pathlib import Path
from typing import Any

from guide_lib import GuideError
from guide_lib.data import Guide


@dataclass(frozen=True)
class PageInfo:
    """Facts read from a page's Markdown before any page renders."""

    title: str | None
    minutes: int
    markers: frozenset[str]
    tokens: frozenset[tuple[str, str]] = frozenset()
    """(kind, id) of every inline token outside code, such as ("svc", "apim")."""


@dataclass(frozen=True)
class Site:
    """Every Markdown page in the build, by docs-relative path."""

    pages: Mapping[str, PageInfo]

    def info(self, path: str) -> PageInfo:
        if path not in self.pages:
            raise GuideError(f"{path} is not a page in this build")
        return self.pages[path]

    def title(self, path: str) -> str:
        title = self.info(path).title
        if not title:
            raise GuideError(f"{path} has no title; give it an H1 or a title in its front matter")
        return title

    def page_with(self, marker: str) -> str:
        """The one page that renders a marker, such as the incidents page for links to incident cards."""
        found = [path for path, info in self.pages.items() if marker in info.markers]
        if len(found) != 1:
            pages = f": {', '.join(found)}" if found else ""
            raise GuideError(f"links need exactly one page with <!-- guide:{marker} -->, found {len(found)}{pages}")
        return found[0]


@dataclass(frozen=True)
class PageContext:
    src_uri: str
    """Docs-relative path, such as mcp/mcp03-tool-poisoning.md."""
    meta: Mapping[str, Any]
    """Validated front matter. Empty for a page without front matter."""
    section: str | None
    """Title of the page's nav section, the default banner eyebrow."""
    link: Callable[..., str]
    """link(docs_path, fragment="") returns the URL of a page or file relative to this page."""
    counter: Iterator[int] = field(default_factory=lambda: count(1))
    """Numbers element ids that must be unique within the page, such as capability note popovers."""


@dataclass(frozen=True)
class Context:
    guide: Guide
    site: Site
    page: PageContext
    render: Callable[..., str]
    """render(partial_name, **variables) returns the partial's output."""
    docs_dir: Path
