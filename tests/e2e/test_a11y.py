from __future__ import annotations

import functools
import re
import subprocess
import sys
from pathlib import Path

import pytest
from playwright.sync_api import Route

import siteserver

AXE = Path(__file__).with_name("node_modules") / "axe-core" / "axe.min.js"
VIEWPORTS = {390: 844, 1280: 800}
BLOCKING_IMPACTS = ("critical", "serious")
CONTRAST_CHECK = siteserver.REPO / "tools" / "verify" / "check_contrast.py"
# A line of check_contrast.py --verbose: the scheme, the pair's label, and the foreground and background it checks.
CHECKED_PAIR = re.compile(
    r"^\s+(?:ok|FAIL)\s+(light|dark)\s+[\d.]+:1 \(needs [\d.]+\) (.+): (#[0-9a-f]{6}) on (#[0-9a-f]{6})$"
)
JOURNEY_PAGE = "/adoption/deployment-architecture/"
# The journey bar's colors as the page draws them, in sRGB: the card, and the bar of a step that is done, current, or
# upcoming, painted over the card.
JOURNEY_COLORS = """journey => {
  const context = Object.assign(document.createElement("canvas"), {width: 1, height: 1}).getContext("2d");
  const paint = (...colors) => {
    context.clearRect(0, 0, 1, 1);
    for (const color of colors) {
      context.fillStyle = color;
      context.fillRect(0, 0, 1, 1);
    }
    const [red, green, blue] = context.getImageData(0, 0, 1, 1).data;
    return "#" + [red, green, blue].map((channel) => channel.toString(16).padStart(2, "0")).join("");
  };
  const card = getComputedStyle(journey).backgroundColor;
  const bar = (step) => paint(card, getComputedStyle(journey.querySelector(`${step} > a`), "::after").backgroundColor);
  return {
    card: paint(card),
    done: bar(".g-journey__step--done"),
    current: bar(".g-journey__step--current"),
    upcoming: bar(".g-journey__step:not(.g-journey__step--done, .g-journey__step--current)"),
  };
}"""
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


@functools.cache
def checked_pairs() -> list[tuple[str, ...]]:
    """(scheme, label, foreground, background) for every pair that check_contrast.py checks."""
    command = [sys.executable, CONTRAST_CHECK, "--verbose"]
    run = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
    pairs = [match.groups() for match in map(CHECKED_PAIR.match, run.stdout.splitlines()) if match]
    if not pairs:
        pytest.fail(f"check_contrast.py lists no pairs:\n{run.stdout}{run.stderr}")
    return pairs


def same_pair(pair: tuple[str, str], other: tuple[str, str]) -> bool:
    """Whether two (foreground, background) pairs of #rrggbb colors are 2 or less apart in every channel, as rounding in
    two separate color conversions can leave them."""
    return all(abs(int(a[i : i + 2], 16) - int(b[i : i + 2], 16)) <= 2 for a, b in zip(pair, other) for i in (1, 3, 5))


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


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_contrast_check_checks_the_journey_bar_as_drawn(open_tab, scheme):
    journey = open_tab(JOURNEY_PAGE, scheme=scheme).page.get_by_role("navigation", name="Adoption journey")
    colors = journey.evaluate(JOURNEY_COLORS)

    # The bar of a step that is done or current must stand out from the card and from the bar of a step to come. The
    # contrast check's pairs for the bar are those whose label names the journey.
    filled = {colors["done"], colors["current"]}
    drawn = {(bar, colors["card"]) for bar in filled} | {(bar, colors["upcoming"]) for bar in filled}
    checked = {(fg, bg) for name, label, fg, bg in checked_pairs() if name == scheme and "journey" in label}
    unchecked = sorted(pair for pair in drawn if not any(same_pair(pair, other) for other in checked))
    stale = sorted(pair for pair in checked if not any(same_pair(pair, other) for other in drawn))
    assert not unchecked and not stale, (
        f"in the {scheme} scheme check_contrast.py leaves out the journey bar's {unchecked} and checks {stale}, "
        "which the page does not draw"
    )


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
