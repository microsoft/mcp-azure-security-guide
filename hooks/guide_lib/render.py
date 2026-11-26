"""The Jinja environment for the component partials, and icon lookup by Material Design Icons name."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import jinja2
from markupsafe import Markup

from guide_lib import GuideError


def icon_lookup(icons_dir: Path) -> Callable[[str], str]:
    """icon(name) returns the SVG markup of one icon file in icons_dir, such as shield-key for shield-key.svg."""

    def icon(name: str) -> str:
        path = icons_dir / f"{name}.svg"
        if not path.is_file():
            raise GuideError(f"no Material Design icon named {name!r}")
        return path.read_text(encoding="utf-8").strip()

    return icon


def renderer(partials_dir: Path, icon: Callable[[str], str]) -> Callable[..., str]:
    """render(partial, **variables) for the partials in partials_dir.

    HTML partials are autoescaped and Markdown partials are not. Undefined variables fail instead of
    rendering empty, and every partial can call icon_svg(name).
    """
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(partials_dir),
        autoescape=jinja2.select_autoescape(enabled_extensions=("html",), default_for_string=False),
        undefined=jinja2.StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.globals["icon_svg"] = lambda name: Markup(icon(name))

    def render(partial: str, **variables: Any) -> str:
        return env.get_template(partial).render(**variables)

    return render
