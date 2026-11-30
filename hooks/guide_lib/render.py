from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import jinja2
from markupsafe import Markup, escape

from guide_lib import GuideError
from guide_lib.context import Renderer

ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def icon_lookup(icons_dir: Path) -> Callable[[str], str]:
    def icon(name: str) -> str:
        path = icons_dir / f"{name}.svg"
        if not path.is_file():
            raise GuideError(f"no Material Design icon named {name!r}")
        return path.read_text(encoding="utf-8").strip()

    return icon


def icon_markup(icon: Callable[[str], str]) -> Callable[[str], Markup]:
    """The icon_svg global of the guide partials and the theme templates."""
    return lambda name: Markup(icon(name))


def nowrap_dates(text: str) -> Markup:
    """The nowrap_dates filter of the theme templates: the text, escaped, with each ISO date in a time element, which
    the guide's CSS keeps on one line. Browsers otherwise break a date after its hyphens."""
    return Markup(ISO_DATE.sub(lambda date: f'<time datetime="{date[0]}">{date[0]}</time>', str(escape(text))))


MARKDOWN_SPECIAL = re.compile(r"([\\`*_{}\[\]#|])")


def md_escape(text: str) -> str:
    """Python-Markdown has no backslash escape for <, so HTML characters become entities first."""
    html_safe = str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return MARKDOWN_SPECIAL.sub(r"\\\1", html_safe)


def renderer(partials_dir: Path, icon: Callable[[str], str]) -> Renderer:
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(partials_dir),
        autoescape=jinja2.select_autoescape(enabled_extensions=("html",), default_for_string=False),
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.globals["icon_svg"] = icon_markup(icon)
    env.filters["md_escape"] = md_escape

    def render(partial: str, **variables: Any) -> str:
        return env.get_template(partial).render(**variables)

    return render
