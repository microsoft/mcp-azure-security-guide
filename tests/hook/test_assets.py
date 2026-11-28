from __future__ import annotations

from selectolax.lexbor import LexborHTMLParser

from guide_lib.assets import optimize_page_assets

BASE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <link href="../../stylesheets/guide/tokens.css" rel="stylesheet">
  <link href="../../stylesheets/guide/print.css" rel="stylesheet">
  <link rel="preload" href="../../fonts/Geist.woff2" as="font" type="font/woff2" crossorigin="">
  <link rel="preload" href="../../fonts/GeistMono.woff2" as="font" type="font/woff2" crossorigin="">
  <link href="../../assets/stylesheets/glightbox.min.css" rel="stylesheet">
  <script src="../../assets/javascripts/glightbox.min.js"></script>
  <style id="glightbox-style">html.glightbox-open {{ overflow: initial; }}</style>
</head>
<body>
  <article>{body}</article>
  <script id="init-glightbox">const lightbox = GLightbox({{"loop": false}});</script>
</body>
</html>"""


def test_strips_glightbox_and_marks_print_css_when_no_lightbox_image():
    html = BASE_HTML.format(body="<p>Plain prose with <code>inline</code> code.</p>")

    out = optimize_page_assets(html)
    tree = LexborHTMLParser(out)

    print_link = tree.css_first('link[href$="stylesheets/guide/print.css"]')
    assert print_link is not None
    assert print_link.attributes.get("media") == "print"
    assert tree.css_first('link[href$="glightbox.min.css"]') is None
    assert tree.css_first('script[src$="glightbox.min.js"]') is None
    assert tree.css_first("style#glightbox-style") is None
    assert tree.css_first("script#init-glightbox") is None
    assert tree.css_first('link[rel="preload"][href$="fonts/GeistMono.woff2"]') is not None


def test_defers_glightbox_and_wraps_init_when_lightbox_image_present():
    html = BASE_HTML.format(body='<a class="glightbox" href="x.webp"><img src="x.webp"></a><code>x</code>')

    out = optimize_page_assets(html)
    tree = LexborHTMLParser(out)

    css = tree.css_first('link[href$="glightbox.min.css"]')
    js = tree.css_first('script[src$="glightbox.min.js"]')
    init = tree.css_first("script#init-glightbox")
    assert css is not None and css.attributes.get("media") == "print" and css.attributes.get("id") == "glightbox-css"
    assert js is not None and "defer" in js.attributes
    assert init is not None
    init_text = init.text(deep=True)
    assert "DOMContentLoaded" in init_text
    assert 'css.media = "all"' in init_text
    assert "GLightbox(" in init_text


def test_drops_geist_mono_preload_only_when_page_has_no_monospace_elements():
    no_mono = BASE_HTML.format(body="<p>Plain prose without monospace.</p>")
    with_badge = BASE_HTML.format(body='<span class="g-risk-card__id">MCP01</span>')

    tree_no_mono = LexborHTMLParser(optimize_page_assets(no_mono))
    tree_with_badge = LexborHTMLParser(optimize_page_assets(with_badge))

    assert tree_no_mono.css_first('link[rel="preload"][href$="fonts/GeistMono.woff2"]') is None
    assert tree_no_mono.css_first('link[rel="preload"][href$="fonts/Geist.woff2"]') is not None
    assert tree_with_badge.css_first('link[rel="preload"][href$="fonts/GeistMono.woff2"]') is not None
