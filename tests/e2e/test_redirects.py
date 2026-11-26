"""Redirects: every old URL in the redirects plugin of mkdocs.yml lands on its target page."""

from __future__ import annotations

import pytest

import sitefacts

REDIRECTS = sitefacts.redirects()


@pytest.mark.parametrize(("old", "target"), REDIRECTS.items(), ids=list(REDIRECTS))
def test_old_url_lands_on_its_page(open_tab, base_url, old, target):
    doc, _, anchor = target.partition("#")
    if not doc.endswith(".md"):
        pytest.skip(f"{old} redirects to another site: {target}")
    expected = base_url + sitefacts.page_path(doc).removeprefix("/") + (f"#{anchor}" if anchor else "")
    tab = open_tab(None)

    with tab.page.expect_response(lambda response: response.url == expected.partition("#")[0]) as landing:
        tab.page.goto(base_url + sitefacts.page_path(old).removeprefix("/"))
    tab.page.wait_for_url(expected)
    assert landing.value.status == 200, f"{old} lands on {expected}, which answers {landing.value.status}"
