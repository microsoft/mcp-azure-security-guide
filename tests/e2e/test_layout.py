"""Layout budgets: the home page length, the header tabs at tablet width, and two taps from the menu to
any page on a phone."""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Error

import sitefacts

# Width, height, and the most screen heights the home page may span.
HOME_BUDGETS = [(1280, 800, 3), (390, 844, 5)]
PHONE = {"width": 390, "height": 844}
START = sitefacts.risk_page("MCP03")
CLICK_PROBLEM = re.compile(r"- (.*(?:intercepts pointer events|outside of the viewport|not visible).*)")


def why(error: Error) -> str:
    """The last reason in a Playwright call log that a click could not happen."""
    problems = CLICK_PROBLEM.findall(str(error))
    reason = problems[-1] if problems else str(error).splitlines()[0]
    return " ".join(reason.replace("\u21b5", " ").split())


@pytest.mark.parametrize(("width", "height", "screens"), HOME_BUDGETS, ids=["1280", "390"])
def test_home_page_fits_its_screen_budget(open_tab, width, height, screens):
    tab = open_tab("/", width=width, height=height)

    length = tab.page.evaluate("document.documentElement.scrollHeight")
    assert length <= screens * height, (
        f"the home page is {length} px long at {width}x{height}, {length / height:.1f} screens, over its budget of {screens}"
    )


def test_header_tabs_fit_at_768(open_tab):
    tab = open_tab("/", width=768, height=1024)
    tabs = tab.page.get_by_role("navigation", name="Tabs")

    assert tabs.is_visible(), "the header tabs are hidden at 768 px"
    links = tabs.get_by_role("link").all()
    assert len(links) == sitefacts.nav_sections(), f"{len(links)} tabs for {sitefacts.nav_sections()} nav sections"
    clipped = []
    for link in links:
        box = link.bounding_box()
        if box is None or box["x"] < 0 or box["x"] + box["width"] > 768:
            clipped.append(f"{link.inner_text().strip()!r} at {box}")
    assert not clipped, "tabs overflow the 768 px header: " + ", ".join(clipped)


@pytest.mark.parametrize("target", sitefacts.nav_pages())
def test_nav_page_is_two_taps_away_on_a_phone(open_tab, base_url, target):
    """Tap the menu button, then tap the page's link. The start is a risk page, which is the deepest
    nav level. To reach that risk page itself, the start is the home page."""
    tab = open_tab(START if target != START else "/", **PHONE)
    page = tab.page

    page.locator("header label[for='__drawer']").click()
    menu = page.get_by_role("navigation", name="Navigation")
    hrefs = menu.locator("a[href]").evaluate_all("links => links.map(link => link.href)")
    candidates = [index for index, href in enumerate(hrefs) if sitefacts.page_of(href) == target and "#" not in href]
    assert candidates, f"the menu has no link to {target}"
    reasons = []
    for index in candidates:
        try:
            menu.locator("a[href]").nth(index).click(timeout=2000)
        except Error as error:
            reasons.append(why(error))
            continue
        page.wait_for_url(base_url + target.removeprefix("/"), timeout=5000)
        return
    pytest.fail(f"no link to {target} can be tapped after one tap on the menu: {'; '.join(reasons)}")
