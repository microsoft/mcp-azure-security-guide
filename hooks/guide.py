from __future__ import annotations

import posixpath
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import unquote, urlsplit

from jinja2 import Environment
from properdocs.config.defaults import ProperDocsConfig
from properdocs.exceptions import PluginError
from properdocs.structure.files import Files
from properdocs.structure.nav import Navigation
from properdocs.structure.pages import Page
from properdocs.utils.meta import get_data

from guide_lib import GuideError
from guide_lib.context import Context, PageContext, Site
from guide_lib.data import front_matter_errors, load_guide
from guide_lib.decorate import decorate
from guide_lib.render import icon_lookup, icon_markup, renderer
from guide_lib.search import excluded_by_front_matter, rewrite_index, without_excluded_elements
from guide_lib.source import expand, scan_page

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schema"
PARTIALS_DIR = ROOT / "overrides" / "partials" / "guide"
ICONS_DIR = ROOT / "icons"
DATA_FOLDER = "data"

_build: dict = {}


def _fail(error: GuideError, where: str = "") -> PluginError:
    return PluginError(f"guide hook: {where}{': ' if where else ''}{error}")


def _icon_exists(name: str) -> bool:
    return (ICONS_DIR / f"{name}.svg").is_file()


def on_config(config: ProperDocsConfig) -> None:
    docs = Path(config.docs_dir)
    try:
        guide = load_guide(
            docs / DATA_FOLDER,
            SCHEMA_DIR,
            page_exists=lambda path: (docs / path).is_file(),
            icon_exists=_icon_exists,
        )
    except GuideError as error:
        raise _fail(error) from None
    config.extra["guide"] = guide.files
    _build.clear()
    _build.update(
        guide=guide,
        render=renderer(PARTIALS_DIR, icon_lookup(ICONS_DIR)),
        pages={},
        search_excluded=set(),
        search_reindexed=[],
    )


def on_env(env: Environment, config: ProperDocsConfig, files: Files) -> Environment:
    env.globals["icon_svg"] = icon_markup(icon_lookup(ICONS_DIR))
    return env


def on_nav(nav: Navigation, config: ProperDocsConfig, files: Files) -> None:
    guide = _build["guide"]
    sections = {page.file.src_uri: page.parent.title for page in nav.pages if page.parent is not None}
    infos, errors = {}, []
    for file in files.documentation_pages():
        body, meta = get_data(file.content_string)
        if meta:
            errors += front_matter_errors(
                meta,
                file.src_uri,
                guide,
                SCHEMA_DIR,
                page_exists=lambda path: files.get_file_from_path(path) is not None,
                icon_exists=_icon_exists,
            )
        infos[file.src_uri] = scan_page(meta, body)
    if errors:
        raise PluginError("guide hook: front matter problems:\n" + "\n".join(f"  {error}" for error in errors))
    _build.update(site=Site(infos, nav=frozenset(page.file.src_uri for page in nav.pages)), sections=sections)


def on_page_markdown(markdown: str, page: Page, config: ProperDocsConfig, files: Files) -> str:
    meta = dict(page.meta)
    ctx = Context(
        guide=_build["guide"],
        site=_build["site"],
        page=PageContext(
            src_uri=page.file.src_uri,
            meta=meta,
            section=_build["sections"].get(page.file.src_uri),
            link=_linker(page, files),
        ),
        render=_build["render"],
        docs_dir=Path(config.docs_dir),
    )
    try:
        expansion = expand(markdown, ctx)
    except GuideError as error:
        raise _fail(error, page.file.src_uri) from None
    _build["pages"][page.file.src_uri] = (ctx, expansion.placeholders)
    summary = ctx.guide.risks[meta["risk"]]["summary"] if "risk" in meta else meta.get("summary")
    if summary:
        page.meta.setdefault("description", summary)
    return expansion.markdown


def on_page_content(html: str, page: Page, config: ProperDocsConfig, files: Files) -> str:
    ctx, placeholders = _build["pages"].pop(page.file.src_uri)
    try:
        return decorate(html, ctx, placeholders, asset=lambda src: _asset(src, page, files))
    except GuideError as error:
        raise _fail(error, page.file.src_uri) from None


def on_page_context(context, page: Page, config: ProperDocsConfig, nav: Navigation):
    """The search plugin indexed the page before this hook runs, and on_post_build corrects its entries."""
    if excluded_by_front_matter(page.meta):
        _build["search_excluded"].add(page.url)
    elif "data-search-exclude" in page.content:
        try:
            content = without_excluded_elements(page.content)
        except GuideError as error:
            raise _fail(error, page.file.src_uri) from None
        _build["search_reindexed"].append(SimpleNamespace(url=page.url, title=page.title, toc=page.toc, content=content))
    return context


def on_post_build(config: ProperDocsConfig) -> None:
    index = Path(config.site_dir) / "search" / "search_index.json"
    if index.is_file():
        rewrite_index(index, _build["search_excluded"], _build["search_reindexed"])


def _linker(page: Page, files: Files):
    def link(path: str, fragment: str = "") -> str:
        file = files.get_file_from_path(path)
        if file is None:
            raise GuideError(f"links to {path}, which is not in this build")
        url = file.url_relative_to(page.file)
        return f"{url}#{fragment}" if fragment else url

    return link


def _asset(src: str, page: Page, files: Files) -> Path | None:
    """The source file of a local img src, which ProperDocs has already made relative to the page URL."""
    parts = urlsplit(src)
    if parts.scheme or parts.netloc or not parts.path:
        return None
    path = posixpath.normpath(posixpath.join(posixpath.dirname(page.url), unquote(parts.path)))
    file = files.get_file_from_path(path)
    return Path(file.abs_src_path) if file is not None and file.abs_src_path else None
