from __future__ import annotations

import functools
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

import yaml

from siteserver import BASE_PATH, REPO

DOCS = REPO / "docs"
SITEMAP_LOC = "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
TOKEN = re.compile(r"\[\[(svc|cap):([\w-]+)\]\]")
CATALOG_MARKER = "<!-- guide:service-catalog -->"


class ConfigLoader(yaml.SafeLoader):
    pass


ConfigLoader.add_multi_constructor("!", lambda loader, suffix, node: None)
ConfigLoader.add_multi_constructor("tag:yaml.org,2002:python/", lambda loader, suffix, node: None)


@functools.cache
def config() -> dict:
    return yaml.load((REPO / "mkdocs.yml").read_text(encoding="utf-8"), Loader=ConfigLoader)


@functools.cache
def data(name: str) -> dict:
    return yaml.safe_load((DOCS / "data" / f"{name}.yml").read_text(encoding="utf-8"))


def page_path(doc: str) -> str:
    stem = doc.removesuffix(".md")
    return "/" + (stem.removesuffix("index") if stem == "index" or stem.endswith("/index") else stem + "/")


def page_of(url: str) -> str:
    return "/" + urlsplit(url).path.removeprefix(BASE_PATH)


def nav_pages() -> list[str]:
    pages: list[str] = []

    def walk(entry: object) -> None:
        if isinstance(entry, str) and entry.endswith(".md"):
            pages.append(page_path(entry))
        elif isinstance(entry, list):
            for item in entry:
                walk(item)
        elif isinstance(entry, dict):
            for item in entry.values():
                walk(item)

    walk(config()["nav"])
    return pages


def nav_sections() -> int:
    """Number of top-level nav entries, which become the header tabs."""
    return len(config()["nav"])


def redirects() -> dict[str, str]:
    for plugin in config()["plugins"]:
        if isinstance(plugin, dict) and "redirects" in plugin:
            return plugin["redirects"]["redirect_maps"]
    return {}


def analytics_property() -> str:
    return config()["extra"]["guide_site"]["analytics_property"]


def sitemap_pages(site: Path) -> list[str]:
    locs = ElementTree.parse(site / "sitemap.xml").getroot().iter(SITEMAP_LOC)
    pages = [page_of(loc.text.strip()) for loc in locs]
    components = page_path("reference/components.md")
    if (DOCS / "reference" / "components.md").is_file() and components not in pages:
        pages.append(components)
    return pages


def risk_page(risk_id: str) -> str:
    return next(page_path(risk["page"]) for risk in data("risks")["risks"] if risk["id"] == risk_id)


def risk_queries() -> list[tuple[str, set[str]]]:
    return [
        (query, {page_path(risk["page"])})
        for risk in data("risks")["risks"]
        for query in (risk["id"], risk["title"], *risk.get("also_known_as", []))
    ]


def service_queries() -> list[tuple[str, set[str]]]:
    services = data("azure_services")
    service_of = {capability["id"]: capability["service"] for capability in services["capabilities"]}
    covering: dict[str, set[str]] = defaultdict(set)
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
    return [(service["name"], covering[service["id"]] | catalog) for service in services["services"]]
