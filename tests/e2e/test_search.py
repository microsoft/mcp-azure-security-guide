"""Search: each risk id, risk title, and former risk name, and each Azure service name, finds the right page
first. A risk's page comes from risks.yml. A service's pages are the pages that cover it, as
sitefacts.service_queries derives them from risks.yml, the [[svc:]] and [[cap:]] tokens in the Markdown,
and the service catalog."""

from __future__ import annotations

from urllib.parse import quote

import pytest
from playwright.sync_api import TimeoutError

import sitefacts

QUERIES = sitefacts.risk_queries() + sitefacts.service_queries()

# Material ranks a page-level result above any section result that matches as many terms. "Azure MCP Server"
# matches the title of MCP09, Shadow MCP Servers, at page level and the service's own section on the Azure
# services page only as a section, so MCP09 comes first. strict=True reports the day this starts to pass.
KNOWN_MISSES = {
    "Azure MCP Server": "Material ranks MCP09's page-level match above the Azure services section for this name",
}


def search_case(query: str, expected: set[str]):
    marks = [pytest.mark.xfail(reason=KNOWN_MISSES[query], strict=True)] if query in KNOWN_MISSES else []
    return pytest.param(query, expected, id=query, marks=marks)


@pytest.mark.parametrize(("query", "expected"), [search_case(query, expected) for query, expected in QUERIES])
def test_search_returns_the_right_page_first(open_tab, query, expected):
    if not expected:
        pytest.fail(f"no page covers {query!r}: no risk lists it, no page cites it, and no page holds the catalog")
    # Material reads ?q= into the search box before it searches, so it runs only the whole query, never a
    # prefix that a reader types on the way.
    tab = open_tab(f"/?q={quote(query)}")
    first = tab.page.locator(".md-search-result__link").first
    try:
        first.wait_for(timeout=10_000)
    except TimeoutError:
        pytest.fail(f"searching {query!r} lists no page")

    found = sitefacts.page_of(first.evaluate("link => link.href"))
    assert found in expected, f"searching {query!r} lists {found} first. Expected one of {sorted(expected)}"
