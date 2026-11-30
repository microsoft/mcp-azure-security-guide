from __future__ import annotations

from urllib.parse import urlsplit

from selectolax.lexbor import LexborHTMLParser, create_tag

PRINT_CSS_SUFFIX = "stylesheets/guide/print.css"
GLIGHTBOX_CSS_SUFFIX = "assets/stylesheets/glightbox.min.css"
GLIGHTBOX_JS_SUFFIX = "assets/javascripts/glightbox.min.js"
GEIST_MONO_SUFFIX = "fonts/GeistMono.woff2"

# Selectors that render with --font-mono / --g-font-mono in the theme or guide CSS.
MONO_SELECTOR = (
    "code, pre, kbd, samp, .font-mono, "
    ".g-banner__meta > li:nth-child(2), .g-chip__id, .g-risk-card__id, "
    ".g-journey__step, .g-incident__meta time"
)


def _path_ends_with(value: str | None, suffix: str) -> bool:
    if not value:
        return False
    path = urlsplit(value).path
    return path == suffix or path.endswith("/" + suffix)


def optimize_page_assets(html: str) -> str:
    """Keep print.css and GLightbox off the critical rendering path and avoid unused font preloads.

    - Adds media="print" to stylesheets/guide/print.css (all its rules are print-only).
    - Removes GLightbox CSS, JS, style, and init script on pages with no .glightbox element.
    - On pages with a .glightbox element, defers glightbox.min.js, loads glightbox.min.css with
      media="print" until DOMContentLoaded, and runs GLightbox initialization on DOMContentLoaded.
    - Drops the GeistMono.woff2 preload on pages that render no monospace elements.
    """
    tree = LexborHTMLParser(html)
    changed = False

    for link in tree.css('link[rel="stylesheet"][href]'):
        if _path_ends_with(link.attributes.get("href"), PRINT_CSS_SUFFIX):
            if link.attributes.get("media") != "print":
                link.attrs["media"] = "print"
                changed = True

    has_lightbox = tree.css_first(".glightbox") is not None
    gl_css = [
        link
        for link in tree.css('link[rel="stylesheet"][href]')
        if _path_ends_with(link.attributes.get("href"), GLIGHTBOX_CSS_SUFFIX)
    ]
    gl_js = [
        script
        for script in tree.css("script[src]")
        if _path_ends_with(script.attributes.get("src"), GLIGHTBOX_JS_SUFFIX)
    ]
    gl_style = tree.css_first("style#glightbox-style")
    gl_init = tree.css_first("script#init-glightbox")

    if not has_lightbox:
        for node in (*gl_css, *gl_js, gl_style, gl_init):
            if node is not None:
                node.decompose()
                changed = True
    else:
        for link in gl_css:
            link.attrs["id"] = "glightbox-css"
            link.attrs["media"] = "print"
            changed = True
        for script in gl_js:
            script.attrs["defer"] = ""
            changed = True
        if gl_init is not None:
            init_code = gl_init.text(deep=True).strip()
            if init_code and "DOMContentLoaded" not in init_code:
                wrapped = create_tag("script")
                wrapped.attrs["id"] = "init-glightbox"
                wrapped.insert_child(
                    'document.addEventListener("DOMContentLoaded", function () {\n'
                    '  var css = document.getElementById("glightbox-css");\n'
                    '  if (css) css.media = "all";\n'
                    f"  {init_code}\n"
                    "});"
                )
                gl_init.replace_with(wrapped)
                changed = True

    if tree.css_first(MONO_SELECTOR) is None:
        for link in tree.css('link[rel="preload"][href]'):
            if _path_ends_with(link.attributes.get("href"), GEIST_MONO_SUFFIX):
                link.decompose()
                changed = True

    return tree.html if changed else html
