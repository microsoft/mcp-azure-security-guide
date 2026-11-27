from __future__ import annotations

import functools
import re
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple, NewType
from urllib.parse import urlsplit
from xml.etree import ElementTree

import yaml
from properdocs.utils.meta import get_data

from siteserver import BASE_PATH, REPO

DOCS = REPO / "docs"
SITEMAP_LOC = "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
TOKEN = re.compile(r"\[\[(svc|cap):([\w-]+)\]\]")
CATALOG_MARKER = "<!-- guide:service-catalog -->"

# Handles from the theme and its search that no role, accessible name, or g- hook reaches. A theme change updates
# them here. ProperDocs' search writes its answer into SEARCH_RESULTS: one article per result, or a paragraph that
# reads NO_SEARCH_RESULTS. ACTIVE_TAB matches the header tab that aria-current marks as the open section.
SEARCH_RESULTS = "#properdocs-search-results"
NO_SEARCH_RESULTS = "No results found"
ACTIVE_TAB = "a[aria-current]:not([aria-current='false'])"

UrlPath = NewType("UrlPath", str)


class SearchQuery(NamedTuple):
    text: str
    right_pages: set[UrlPath]


class EnvAndPythonTagsAsNoneLoader(yaml.SafeLoader):
    pass


EnvAndPythonTagsAsNoneLoader.add_multi_constructor("!", lambda loader, suffix, node: None)
EnvAndPythonTagsAsNoneLoader.add_multi_constructor("tag:yaml.org,2002:python/", lambda loader, suffix, node: None)


@functools.cache
def config() -> dict:
    return yaml.load((REPO / "properdocs.yml").read_text(encoding="utf-8"), Loader=EnvAndPythonTagsAsNoneLoader)


@functools.cache
def data(name: str) -> dict:
    return yaml.safe_load((DOCS / "data" / f"{name}.yml").read_text(encoding="utf-8"))


def page_path(doc: str) -> UrlPath:
    stem = doc.removesuffix(".md")
    return UrlPath("/" + (stem.removesuffix("index") if stem == "index" or stem.endswith("/index") else stem + "/"))


def page_of(url: str) -> UrlPath:
    return UrlPath("/" + urlsplit(url).path.removeprefix(BASE_PATH))


def pages_under(entry: object) -> list[UrlPath]:
    """Docs pages that a nav entry lists at any depth, in nav order."""
    if isinstance(entry, str):
        return [page_path(entry)] if entry.endswith(".md") else []
    items = entry.values() if isinstance(entry, dict) else entry if isinstance(entry, list) else []
    return [page for item in items for page in pages_under(item)]


def nav_pages() -> list[UrlPath]:
    return pages_under(config()["nav"])


def nav_section_of(page: str) -> str | None:
    """Label of the top-level nav section that lists the page at any depth, or None for a page outside every
    section, such as Home."""
    sections = (item for entry in config()["nav"] if isinstance(entry, dict) for item in entry.items())
    return next((label for label, item in sections if isinstance(item, list) and page in pages_under(item)), None)


def nav_sections() -> list[str]:
    """Labels of the top-level nav sections, which become the header tabs. A top-level page such as Home is not a
    section, and the site title links it."""
    entries = [entry for entry in config()["nav"] if isinstance(entry, dict)]
    return [label for entry in entries for label, item in entry.items() if isinstance(item, list)]


def redirects() -> dict[str, str]:
    for plugin in config()["plugins"]:
        if isinstance(plugin, dict) and "redirects" in plugin:
            return plugin["redirects"]["redirect_maps"]
    return {}


def analytics_property() -> str:
    return config()["extra"]["guide_site"]["analytics_property"]


def sitemap_pages(site: Path) -> list[UrlPath]:
    locs = ElementTree.parse(site / "sitemap.xml").getroot().iter(SITEMAP_LOC)
    listed = [page_of(loc.text.strip()) for loc in locs]
    return listed + [page for page in pages_left_out_of_sitemap() if page not in listed]


def pages_left_out_of_sitemap() -> list[UrlPath]:
    pages = []
    for markdown in sorted(DOCS.rglob("*.md")):
        _, meta = get_data(markdown.read_text(encoding="utf-8"))
        if meta.get("sitemap") is False or (meta.get("search") or {}).get("exclude") is True:
            pages.append(page_path(markdown.relative_to(DOCS).as_posix()))
    return pages


def risk_page(risk_id: str) -> UrlPath:
    return next(page_path(risk["page"]) for risk in data("risks")["risks"] if risk["id"] == risk_id)


def risk_queries() -> list[SearchQuery]:
    return [
        SearchQuery(text, {page_path(risk["page"])})
        for risk in data("risks")["risks"]
        for text in (risk["id"], risk["title"], *risk.get("also_known_as", []))
    ]


def service_queries() -> list[SearchQuery]:
    services = data("azure_services")
    service_of = {capability["id"]: capability["service"] for capability in services["capabilities"]}
    covering: dict[str, set[UrlPath]] = defaultdict(set)
    for risk in data("risks")["risks"]:
        for service in risk["services"]:
            covering[service].add(page_path(risk["page"]))
    catalog = set()
    for markdown in DOCS.rglob("*.md"):
        text = markdown.read_text(encoding="utf-8")
        page = page_path(markdown.relative_to(DOCS).as_posix())
        for kind, ident in TOKEN.findall(text):
            covering[ident if kind == "svc" else service_of.get(ident, "")].add(page)
        if CATALOG_MARKER in text:
            catalog.add(page)
    return [SearchQuery(service["name"], covering[service["id"]] | catalog) for service in services["services"]]
