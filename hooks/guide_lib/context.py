from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, field
from itertools import count
from pathlib import Path
from typing import Any, Protocol

from guide_lib import GuideError
from guide_lib.data import Guide


class Linker(Protocol):
    def __call__(self, path: str, fragment: str = "") -> str: ...


class Renderer(Protocol):
    def __call__(self, partial: str, /, **variables: Any) -> str: ...


@dataclass(frozen=True)
class PageInfo:
    title: str | None
    minutes: int
    markers: frozenset[str]
    tokens: frozenset[tuple[str, str]] = frozenset()


@dataclass(frozen=True)
class Site:
    pages: Mapping[str, PageInfo]
    nav: tuple[str, ...]
    """The pages in the nav, in reading order: the order of the pager under each page."""

    def info(self, path: str) -> PageInfo:
        if path not in self.pages:
            raise GuideError(f"{path} is not a page in this build")
        return self.pages[path]

    def pager(self, path: str) -> frozenset[str]:
        """The pages the pager under path links to: the ones before and after it in the nav."""
        if path not in self.nav:
            return frozenset()
        index = self.nav.index(path)
        return frozenset(self.nav[max(0, index - 1) : index] + self.nav[index + 1 : index + 2])

    def title(self, path: str) -> str:
        title = self.info(path).title
        if not title:
            raise GuideError(f"{path} has no title; give it an H1 or a title in its front matter")
        return title

    def page_with(self, marker: str) -> str:
        found = [path for path, info in self.pages.items() if marker in info.markers]
        if len(found) != 1:
            pages = f": {', '.join(found)}" if found else ""
            raise GuideError(f"links need exactly one page with <!-- guide:{marker} -->, found {len(found)}{pages}")
        return found[0]


@dataclass(frozen=True)
class PageContext:
    src_uri: str
    meta: Mapping[str, Any]
    section: str | None
    link: Linker
    counter: Iterator[int] = field(default_factory=lambda: count(1))


@dataclass(frozen=True)
class Context:
    guide: Guide
    site: Site
    page: PageContext
    render: Renderer
    docs_dir: Path
    # The abbreviations appended to every page, term to expansion, for text the abbr extension never sees.
    terms: Mapping[str, str] = field(default_factory=dict)
