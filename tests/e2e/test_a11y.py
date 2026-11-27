from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import Route

AXE = Path(__file__).with_name("node_modules") / "axe-core" / "axe.min.js"
VIEWPORTS = {390: 844, 1280: 800}
BLOCKING_IMPACTS = ("critical", "serious")
SCROLL_WIDTHS = [390, 768, 1024, 1280]
TWO_FRAMES = "() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))"
FONTS_IN = "async () => { await document.fonts.ready; }"
# Each region a reader can see that scrolls, yet neither takes the keyboard focus nor holds something that does. A
# region that holds a link scrolls to it when the link takes the focus, and the arrow keys scroll it from there.
UNREACHABLE_SCROLLERS = """() => {
  const shown = (element) => element.checkVisibility({visibilityProperty: true});
  const tabbable = (element) => element.tabIndex >= 0 && !element.disabled && shown(element);
  const scrolls = (element) => {
    const style = getComputedStyle(element);
    return (/auto|scroll/.test(style.overflowX) && element.scrollWidth > element.clientWidth) ||
      (/auto|scroll/.test(style.overflowY) && element.scrollHeight > element.clientHeight);
  };
  const tag = (element) => element.outerHTML.slice(0, element.outerHTML.indexOf(">") + 1);
  return [...document.body.querySelectorAll("*")]
    .filter((element) => shown(element) && scrolls(element))
    .filter((element) => !tabbable(element) && ![...element.querySelectorAll("*")].some(tabbable))
    .map((element) => `${tag(element.parentElement)} ${tag(element)}`);
}"""


def describe(violation: dict) -> str:
    targets = ", ".join(" ".join(node["target"]) for node in violation["nodes"][:5])
    more = f" and {len(violation['nodes']) - 5} more" if len(violation["nodes"]) > 5 else ""
    return f"{violation['id']} ({violation['impact']}): {violation['help']} at {targets}{more}"


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", VIEWPORTS)
def test_no_serious_or_critical_violations(open_tab, sitemap_page, width, scheme):
    if not AXE.is_file():
        pytest.fail(f"{AXE} is missing. Run npm ci in tests/e2e.")
    tab = open_tab(sitemap_page, width=width, height=VIEWPORTS[width], scheme=scheme)
    tab.page.add_script_tag(path=AXE)
    violations = tab.page.evaluate("async () => (await axe.run(document, {resultTypes: ['violations']})).violations")

    blocking = [violation for violation in violations if violation["impact"] in BLOCKING_IMPACTS]
    if blocking:
        pytest.fail("\n".join(map(describe, blocking)))


@pytest.mark.parametrize("width", SCROLL_WIDTHS)
def test_every_region_that_scrolls_takes_the_keyboard(open_blank_tab, base_url, sitemap_page, width):
    # The fonts arrive after the page has first drawn, as on a slow connection. A font that arrives widens the text in
    # a code block or a table without resizing the block, so a block that fit in the fallback font can scroll after.
    page = open_blank_tab(width=width, height=800).page
    late_fonts: list[Route] = []
    arrived = False

    def hold(route: Route) -> None:
        if arrived:
            route.fallback()
        else:
            late_fonts.append(route)

    page.route("**/*.woff2", hold)
    page.goto(base_url + sitemap_page.removeprefix("/"), wait_until="domcontentloaded")
    page.evaluate(TWO_FRAMES)
    arrived = True
    for font in late_fonts:
        font.fallback()
    page.wait_for_load_state("load")
    page.evaluate(FONTS_IN)
    page.evaluate(TWO_FRAMES)

    unreachable = page.evaluate(UNREACHABLE_SCROLLERS)
    assert not unreachable, (
        f"on {sitemap_page} at {width} px a keyboard cannot reach these regions, which scroll: {unreachable}"
    )
