from __future__ import annotations

import pytest

import sitefacts

PAGES = ["/start/baseline/", sitefacts.risk_page("MCP03")]
CHROME = "header.md-header, nav:not(article nav)"


@pytest.mark.parametrize("path", PAGES)
def test_print_shows_content_without_header_or_navigation(open_tab, path):
    tab = open_tab(path)
    tab.page.emulate_media(media="print")

    shown = [
        element.evaluate("e => e.outerHTML.slice(0, e.outerHTML.indexOf('>') + 1)")
        for element in tab.page.locator(CHROME).all()
        if element.is_visible()
    ]
    assert not shown, f"printing {path} shows: {', '.join(shown)}"
    assert tab.page.locator("article").first.is_visible(), f"printing {path} hides the page content"
