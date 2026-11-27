from __future__ import annotations

import re

import pytest
from playwright.sync_api import Error, Locator, Page

import sitefacts

HOME_BUDGETS = [(1280, 800, 3), (390, 844, 5)]
PHONE = {"width": 390, "height": 844}
# The header shows the section tabs from shadcn's lg breakpoint and the Menu button below it. Measured: at 1023 px the
# tabs are hidden and the Menu button shows, and at 1024 px the tabs show, the last one ending at 718 px.
TABS_FROM = 1024
START = sitefacts.risk_page("MCP03")
# A page deep in a section, one in a nested section, a section's only page, and the home page, which no section holds.
TAB_PAGES = [START, sitefacts.page_path("adoption/build/testing.md"), sitefacts.page_path("workshop/index.md"), "/"]
DIAGRAM_PAGES = [START, sitefacts.page_path("adoption/deployment-architecture.md")]
# The smallest text a diagram may draw, in CSS px, by the drawing that shows: the narrow one on a phone, the wide one
# on a tablet or a desktop.
TEXT_FLOORS = {"narrow": 14, "wide": 11.4}
# The size each text in a drawing renders at: its font size in the drawing's units times the drawing's vertical scale.
TEXT_SIZES = """drawing => [...drawing.querySelectorAll("text, tspan")].map((text) => {
  const scale = text.getScreenCTM();
  return parseFloat(getComputedStyle(text).fontSize) * Math.hypot(scale.c, scale.d);
})"""
# The computed styles that set one tab apart from another for a sighted reader.
LOOK = """link => ["color", "backgroundColor", "fontWeight", "textDecorationLine", "boxShadow"]
  .map((name) => getComputedStyle(link)[name])"""
CLICK_PROBLEM = re.compile(r"- (.*(?:intercepts pointer events|outside of the viewport|not visible).*)")


def click_failure_reason(error: Error) -> str:
    problems = CLICK_PROBLEM.findall(str(error))
    reason = problems[-1] if problems else str(error).splitlines()[0]
    return " ".join(reason.replace("\u21b5", " ").split())


def open_menu(page: Page) -> Locator:
    """Tap the header's Menu button and return the menu's navigation. The verify-mcp-guide skill uses it too."""
    page.get_by_role("button", name="Toggle Menu").click()
    menu = page.get_by_role("dialog", name="Menu").get_by_role("navigation", name="Navigation")
    menu.wait_for()
    return menu


@pytest.mark.parametrize(("width", "height", "screens"), HOME_BUDGETS, ids=["1280", "390"])
def test_home_page_fits_its_screen_budget(open_tab, width, height, screens):
    tab = open_tab("/", width=width, height=height)

    length = tab.page.evaluate("document.documentElement.scrollHeight")
    assert length <= screens * height, (
        f"the home page is {length} px long at {width}x{height}, {length / height:.1f} screens, over its budget of {screens}"
    )


@pytest.mark.parametrize("width", [390, 768, 1024, 1280])
def test_page_does_not_scroll_sideways(open_tab, sitemap_page, width):
    tab = open_tab(sitemap_page, width=width, height=844)

    overflow = tab.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    assert overflow <= 0, f"{sitemap_page} scrolls {overflow} px sideways at {width} px wide"


@pytest.mark.parametrize("width", [390, 768, 1280])
@pytest.mark.parametrize("path", DIAGRAM_PAGES)
def test_diagram_text_is_large_enough_to_read(open_tab, path, width):
    figures = open_tab(path, width=width, height=844).page.locator(".g-diagram").all()

    assert figures, f"{path} shows no diagram"
    small = []
    for figure in figures:
        name = figure.get_attribute("id")
        drawings = {layout: figure.locator(f".g-diagram__art--{layout}").get_by_role("img") for layout in TEXT_FLOORS}
        shown = [layout for layout, drawing in drawings.items() if drawing.count()]
        assert len(shown) == 1, f"on {path} at {width} px {name} shows {len(shown)} drawings: {shown}"
        layout = shown[0]
        sizes = drawings[layout].evaluate(TEXT_SIZES)
        assert sizes, f"on {path} at {width} px the {layout} drawing of {name} has no text"
        if min(sizes) < TEXT_FLOORS[layout]:
            small.append(f"{name} draws {layout} text at {min(sizes):.2f} px, under {TEXT_FLOORS[layout]} px")
    assert not small, f"on {path} at {width} px " + "; ".join(small)


def test_header_tabs_fit_where_they_appear(open_tab):
    tab = open_tab("/", width=TABS_FROM, height=800)
    tabs = tab.page.get_by_role("navigation", name="Tabs")

    assert tabs.is_visible(), f"the header tabs are hidden at {TABS_FROM} px"
    links = tabs.get_by_role("link").all()
    sections = sitefacts.nav_sections()
    assert len(links) == len(sections), f"{len(links)} tabs for {len(sections)} nav sections"
    clipped = []
    for link in links:
        box = link.bounding_box()
        if box is None or box["x"] < 0 or box["x"] + box["width"] > TABS_FROM:
            clipped.append(f"{link.inner_text().strip()!r} at {box}")
    assert not clipped, f"tabs overflow the {TABS_FROM} px header: " + ", ".join(clipped)


@pytest.mark.parametrize("width", [TABS_FROM, 1280])
@pytest.mark.parametrize("path", TAB_PAGES)
def test_header_tabs_mark_the_open_section(open_tab, path, width):
    tab = open_tab(path, width=width, height=800)
    tabs = tab.page.get_by_role("navigation", name="Tabs")
    section = sitefacts.nav_section_of(path)

    marked = [" ".join(text.split()) for text in tabs.locator(sitefacts.ACTIVE_TAB).all_inner_texts()]
    assert marked == ([section] if section else []), f"on {path} at {width} px aria-current marks the tabs {marked}"
    if section:
        looks = {" ".join(link.inner_text().split()): link.evaluate(LOOK) for link in tabs.get_by_role("link").all()}
        current = looks.pop(section)
        alike = [name for name, look in looks.items() if look == current]
        assert not alike, f"on {path} at {width} px the {section} tab looks the same as {alike}"


def test_menu_names_every_section_just_below_the_tabs(open_tab):
    width = TABS_FROM - 1
    tab = open_tab("/", width=width, height=800)

    menu = open_menu(tab.page)
    missing = [section for section in sitefacts.nav_sections() if not menu.get_by_text(section, exact=True).count()]
    assert not missing, f"at {width} px the header's menu does not name the sections {missing}"


@pytest.mark.parametrize("target", sitefacts.nav_pages())
def test_nav_page_is_two_taps_away_on_a_phone(open_tab, base_url, target):
    tab = open_tab(START if target != START else "/", **PHONE)
    page = tab.page

    menu = open_menu(page)
    hrefs = menu.locator("a[href]").evaluate_all("links => links.map(link => link.href)")
    candidates = [index for index, href in enumerate(hrefs) if sitefacts.page_of(href) == target and "#" not in href]
    assert candidates, f"the menu has no link to {target}"
    reasons = []
    for index in candidates:
        try:
            menu.locator("a[href]").nth(index).click(timeout=2000)
        except Error as error:
            reasons.append(click_failure_reason(error))
            continue
        page.wait_for_url(base_url + target.removeprefix("/"), timeout=5000)
        return
    pytest.fail(f"no link to {target} can be tapped after one tap on the menu: {'; '.join(reasons)}")
