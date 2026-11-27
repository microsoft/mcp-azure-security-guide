from __future__ import annotations

import re

import pytest
from playwright.sync_api import ConsoleMessage, Locator, Page, TimeoutError

import sitefacts
from test_consent import STUBS
from test_layout import PHONE

QUERIES = sitefacts.risk_queries() + sitefacts.service_queries()
GLOSSARY = sitefacts.page_path("glossary.md")

# Search weighs a whole page twice as much as a section. "Azure MCP Server" lists Testing MCP servers and MCP09, Shadow
# MCP Servers, whole pages with MCP and server in their titles, before the Azure services section named for the
# service, which comes fifth. strict=True reports the day this starts to pass.
KNOWN_MISSES = {
    "Azure MCP Server": "whole pages titled for MCP servers rank above the Azure services section for this name",
}

# For each element, how many pixels at its left and at its right the screen or a box of the open dialog that clips
# its content hides.
CUT_OFF = """elements => elements.map((element) => {
  const box = element.getBoundingClientRect();
  let left = 0;
  let right = document.documentElement.clientWidth;
  for (let parent = element.parentElement; parent; parent = parent.parentElement) {
    if (getComputedStyle(parent).overflowX !== "visible") {
      const edge = parent.getBoundingClientRect();
      left = Math.max(left, edge.left + parent.clientLeft);
      right = Math.min(right, edge.left + parent.clientLeft + parent.clientWidth);
    }
    if (parent.matches(":modal")) break;
  }
  return [Math.max(0, Math.round(left - box.left)), Math.max(0, Math.round(box.right - right))];
})"""
# For the focused element and each element around it up to the open dialog that draws an outline: how many pixels of
# the outline the screen or a box that clips its content hides, as [top, right, bottom, left].
FOCUS_RING_CUT_OFF = """focused => {
  const cuts = [];
  for (let element = focused; element; element = element.parentElement) {
    const style = getComputedStyle(element);
    const width = parseFloat(style.outlineWidth);
    if (style.outlineStyle !== "none" && width > 0) {
      const reach = parseFloat(style.outlineOffset) + width;
      const box = element.getBoundingClientRect();
      const edges = [0, document.documentElement.clientWidth, innerHeight, 0];
      for (let parent = element.parentElement; parent; parent = parent.parentElement) {
        if (getComputedStyle(parent).overflow !== "visible") {
          const edge = parent.getBoundingClientRect();
          const top = edge.top + parent.clientTop;
          const left = edge.left + parent.clientLeft;
          edges[0] = Math.max(edges[0], top);
          edges[1] = Math.min(edges[1], left + parent.clientWidth);
          edges[2] = Math.min(edges[2], top + parent.clientHeight);
          edges[3] = Math.max(edges[3], left);
        }
        if (parent.matches(":modal")) break;
      }
      const ring = [box.top - reach, box.right + reach, box.bottom + reach, box.left - reach];
      const cut = [edges[0] - ring[0], ring[1] - edges[1], ring[2] - edges[2], edges[3] - ring[3]];
      cuts.push(cut.map((pixels) => Math.max(0, Math.round(pixels))));
    }
    if (element.matches(":modal")) break;
  }
  return cuts;
}"""
PILCROW = "\u00b6"
# Each result: the page it opens, and the text it shows under its title.
RESULT_TEXTS = """results => results.map((result) => [result.querySelector("a").href, result.querySelector("p").textContent])"""
# A space that running text does not have: before a closing mark, or after an opening bracket.
LOOSE_MARK = re.compile(r"\w\s+[.,;:!?)\]](?=\s|$)|[(\[]\s+\w")


def open_search(page: Page) -> Locator:
    """Choose the header's search button and return the search box. The verify-mcp-guide skill uses it too."""
    page.get_by_role("banner").get_by_role("button", name="Search").click()
    box = page.get_by_role("searchbox", name="Search documentation")
    box.wait_for()
    return box


def first_result(page: Page, box: Locator, query: str) -> Locator:
    """Search for the query in the open search box and return the first result's link."""
    first = page.get_by_role("dialog", name="Search").get_by_role("link").first
    # Filling the box searches the whole query once, never a prefix that a reader types on the way. Search drops a
    # query that arrives before its index has loaded, so a query that lists nothing goes in again.
    for _ in range(3):
        box.fill(query)
        try:
            first.wait_for(timeout=3000)
            return first
        except TimeoutError:
            continue
    pytest.fail(f"searching {query!r} lists no page")


def search_case(query: sitefacts.SearchQuery):
    marks = [pytest.mark.xfail(reason=KNOWN_MISSES[query.text], strict=True)] if query.text in KNOWN_MISSES else []
    return pytest.param(query.text, query.right_pages, id=query.text, marks=marks)


@pytest.mark.parametrize(("query", "expected"), [search_case(query) for query in QUERIES])
def test_search_returns_the_right_page_first(open_tab, query, expected):
    if not expected:
        pytest.fail(f"no page covers {query!r}: no risk lists it, no page cites it, and no page holds the catalog")
    page = open_tab("/").page
    first = first_result(page, open_search(page), query)

    found = sitefacts.page_of(first.evaluate("link => link.href"))
    assert found in expected, f"searching {query!r} lists {found} first. Expected one of {sorted(expected)}"


def test_search_shows_its_box_and_results_whole_on_a_phone(open_tab):
    page = open_tab("/", **PHONE).page
    box = open_search(page)
    first_result(page, box, "MCP05")

    results = page.locator(f"{sitefacts.SEARCH_RESULTS} article").evaluate_all(CUT_OFF)
    cuts = {"the search box": box.evaluate_all(CUT_OFF)[0]} | {f"result {n}": cut for n, cut in enumerate(results, 1)}
    hidden = {part: cut for part, cut in cuts.items() if any(cut)}
    assert not hidden, (
        f"at {PHONE['width']} px the search dialog cuts off {len(hidden)} parts, by [left, right] px, such as "
        f"{dict(list(hidden.items())[:3])}"
    )


@pytest.mark.parametrize("width", [PHONE["width"], 1280])
def test_search_box_shows_its_whole_focus_ring(open_tab, width):
    page = open_tab("/", width=width, height=PHONE["height"]).page
    box = open_search(page)

    assert box.evaluate("box => box === document.activeElement"), "opening search does not put the focus in its box"
    rings = box.evaluate(FOCUS_RING_CUT_OFF)
    assert rings, f"at {width} px the focused search box draws no focus ring around itself or its row"
    cut = [ring for ring in rings if any(ring)]
    assert not cut, (
        f"at {width} px the search dialog hides part of the box's focus ring, by [top, right, bottom, left] px: {cut}"
    )


def test_search_results_leave_out_the_headings_permalink_marks(open_tab):
    page = open_tab("/").page
    first_result(page, open_search(page), "MCP03")

    results = page.locator(f"{sitefacts.SEARCH_RESULTS} article").all_inner_texts()
    marked = [result.splitlines()[0] for result in results if PILCROW in result]
    assert not marked, f"searching MCP03 lists results whose text shows the headings' {PILCROW} links: {marked}"


def test_a_pages_search_result_opens_with_its_title_and_summary(open_tab):
    risk = next(risk for risk in sitefacts.data("risks")["risks"] if risk["id"] == "MCP03")
    path = sitefacts.risk_page(risk["id"])
    page = open_tab("/").page
    first_result(page, open_search(page), risk["title"])

    results = page.locator(f"{sitefacts.SEARCH_RESULTS} article").evaluate_all(RESULT_TEXTS)
    text = next(text for href, text in results if sitefacts.page_of(href) == path and "#" not in href)
    opening = f"{risk['id']}: {risk['title']} {risk['summary']} "
    assert text.startswith(opening) and risk["owasp_id"] not in text, (
        f"the search result for {path} reads {text!r}, not its title and summary {opening!r} and then its text"
    )


def test_search_results_keep_punctuation_next_to_the_words_it_follows(open_tab):
    page = open_tab("/").page
    first_result(page, open_search(page), "tool poisoning")

    results = page.locator(f"{sitefacts.SEARCH_RESULTS} article").evaluate_all(RESULT_TEXTS)
    terms = [(href, text) for href, text in results if sitefacts.page_of(href) == GLOSSARY]
    assert terms, "searching tool poisoning lists no glossary term"
    loose = {href.partition("#")[2]: LOOSE_MARK.findall(text) for href, text in terms if LOOSE_MARK.search(text)}
    assert not loose, f"searching tool poisoning lists glossary terms whose text puts a space at a mark: {loose}"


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
