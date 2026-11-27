from __future__ import annotations

import pytest
from playwright.sync_api import ConsoleMessage, Locator, Page, TimeoutError

import sitefacts
from test_consent import STUBS

QUERIES = sitefacts.risk_queries() + sitefacts.service_queries()

# Search weighs a whole page twice as much as a section. "Azure MCP Server" lists Testing MCP servers and MCP09, Shadow
# MCP Servers, whole pages with MCP and server in their titles, before the Azure services section named for the
# service, which comes fifth. strict=True reports the day this starts to pass.
KNOWN_MISSES = {
    "Azure MCP Server": "whole pages titled for MCP servers rank above the Azure services section for this name",
}


def open_search(page: Page) -> Locator:
    """Choose the header's search button and return the search box. The verify-mcp-guide skill uses it too."""
    page.get_by_role("banner").get_by_role("button", name="Search").click()
    box = page.get_by_role("searchbox", name="Search documentation")
    box.wait_for()
    return box


def search_case(query: sitefacts.SearchQuery):
    marks = [pytest.mark.xfail(reason=KNOWN_MISSES[query.text], strict=True)] if query.text in KNOWN_MISSES else []
    return pytest.param(query.text, query.right_pages, id=query.text, marks=marks)


@pytest.mark.parametrize(("query", "expected"), [search_case(query) for query in QUERIES])
def test_search_returns_the_right_page_first(open_tab, query, expected):
    if not expected:
        pytest.fail(f"no page covers {query!r}: no risk lists it, no page cites it, and no page holds the catalog")
    page = open_tab("/").page
    box = open_search(page)
    first = page.get_by_role("dialog", name="Search").get_by_role("link").first
    # Filling the box searches the whole query once, never a prefix that a reader types on the way. Search drops a
    # query that arrives before its index has loaded, so a query that lists nothing goes in again.
    for _ in range(3):
        box.fill(query)
        try:
            first.wait_for(timeout=3000)
            break
        except TimeoutError:
            continue
    else:
        pytest.fail(f"searching {query!r} lists no page")

    found = sitefacts.page_of(first.evaluate("link => link.href"))
    assert found in expected, f"searching {query!r} lists {found} first. Expected one of {sorted(expected)}"


def test_shared_search_link_opens_search_with_its_results(open_blank_tab, base_url):
    # The consent script is stubbed, so a request the browser suite blocks does not log an error of its own.
    page = open_blank_tab(stubs=STUBS).page
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def log(message: ConsoleMessage) -> None:
        if message.type == "error":
            errors.append(message.text)

    page.on("console", log)
    query, expected = "MCP05", sitefacts.risk_page("MCP05")

    page.goto(f"{base_url}?q={query}")
    dialog = page.get_by_role("dialog", name="Search")
    first = dialog.get_by_role("link").first
    try:
        first.wait_for(timeout=5000)
    except TimeoutError:
        shown = "open" if dialog.is_visible() else "closed"
        pytest.fail(f"?q={query} lists no result. The search dialog is {shown}. Errors: {errors}")
    box = page.get_by_role("searchbox", name="Search documentation")
    assert box.input_value() == query, f"?q={query} leaves {box.input_value()!r} in the search box"
    found = sitefacts.page_of(first.evaluate("link => link.href"))
    assert found == expected, f"?q={query} lists {found} first. Expected {expected}"
    assert not errors, f"?q={query} logs errors: {errors}"
