"""Checklists: a reader ticks a box or its row, and the page keeps the ticks in this browser."""

from __future__ import annotations

import io
import re
from collections.abc import Iterator
from urllib.parse import urlsplit

import pytest
from PIL import Image
from playwright.sync_api import Browser, Page, expect

BASELINE = "/start/baseline/"
ITEMS = 21


def rows(page: Page):
    return page.locator("article .typography li.task-list-item")


def boxes(page: Page):
    return page.locator("article .typography .task-list-item input[type=checkbox]")


def click_text(page: Page, index: int) -> None:
    """Clicks the item's words, right of its box."""
    rows(page).nth(index).click(position={"x": 60, "y": 10})


def ticked(page: Page) -> list[bool]:
    return boxes(page).evaluate_all("boxes => boxes.map(box => box.checked)")


def progress(page: Page) -> str:
    return " ".join(page.get_by_role("status").filter(has_text=" done").inner_text().split())


def test_a_click_on_an_item_or_its_box_toggles_it_and_counts_it(open_tab):
    page = open_tab(BASELINE).page

    click_text(page, 0)
    assert ticked(page)[:3] == [True, False, False]
    assert progress(page) == f"1 of {ITEMS} done"

    boxes(page).nth(2).click()
    assert ticked(page)[:3] == [True, False, True]
    assert progress(page) == f"2 of {ITEMS} done"

    click_text(page, 0)
    assert ticked(page)[:3] == [False, False, True]
    assert progress(page) == f"1 of {ITEMS} done"


def test_a_link_inside_an_item_opens_without_ticking_it(open_tab):
    page = open_tab(BASELINE).page
    link = rows(page).nth(1).get_by_role("link").first
    target = link.evaluate("link => link.href")

    link.click()
    page.wait_for_url(target)
    page.go_back()

    assert not any(ticked(page))


def test_ticks_survive_a_reload_and_stay_on_their_page(open_tab):
    page = open_tab(BASELINE).page
    click_text(page, 1)
    click_text(page, 20)

    page.reload()

    assert [index for index, on in enumerate(ticked(page)) if on] == [1, 20]
    assert progress(page) == f"2 of {ITEMS} done"
    page.goto(page.url.replace("start/baseline/", "mcp/mcp01-token-mismanagement/"))
    assert not any(ticked(page))


def test_space_toggles_a_focused_box_that_shows_its_focus_ring(open_tab):
    page = open_tab(BASELINE).page
    page.locator("[id='1-start-read-only'] a.headerlink").focus()
    page.keyboard.press("Tab")
    box = boxes(page).first
    expect(box).to_be_focused()
    ring = box.evaluate("box => [getComputedStyle(box).outlineStyle, parseFloat(getComputedStyle(box).outlineWidth)]")
    assert ring[0] != "none" and ring[1] >= 2, f"the focused box draws outline {ring}"

    page.keyboard.press("Space")
    assert ticked(page)[0]
    page.keyboard.press("Space")
    assert not ticked(page)[0]


def test_reset_clears_every_box_and_restore_brings_them_back(open_tab):
    page = open_tab(BASELINE).page
    for index in (0, 5, 20):
        click_text(page, index)

    page.get_by_role("button", name="Reset progress").click()
    assert not any(ticked(page))
    assert progress(page) == f"0 of {ITEMS} done"

    page.get_by_role("button", name="Restore progress").click()
    assert [index for index, on in enumerate(ticked(page)) if on] == [0, 5, 20]

    page.get_by_role("button", name="Reset progress").click()
    page.reload()
    assert not any(ticked(page))
    expect(page.get_by_role("button", name=re.compile("progress"))).to_be_hidden()


@pytest.mark.parametrize("width", [390, 1280])
def test_the_first_tick_and_the_last_untick_move_nothing_below_the_list(open_tab, width):
    page = open_tab(BASELINE, width=width).page
    below = page.locator("article .typography div.g-checklist + *")

    def top() -> float:
        return below.evaluate("element => element.getBoundingClientRect().top + scrollY")

    at_rest = top()
    click_text(page, 0)
    assert top() == at_rest, "the first tick moves the content below the list"
    click_text(page, 0)
    assert top() == at_rest, "the last untick moves the content below the list"


def test_every_tick_counts_toward_all_done(open_tab):
    page = open_tab("/mcp/mcp01-token-mismanagement/").page
    count = boxes(page).count()
    for index in range(count):
        boxes(page).nth(index).check()

    assert progress(page) == f"All {count} done"


def test_each_box_is_named_by_its_item_text(open_tab):
    page = open_tab(BASELINE).page
    texts = rows(page).evaluate_all("rows => rows.map(row => row.innerText.split(/\\s+/).join(' ').trim())")

    assert len(texts) == ITEMS
    for text in texts:
        expect(page.get_by_role("checkbox", name=text, exact=True)).to_have_count(1)


def test_boxes_still_tick_when_the_browser_blocks_storage(open_blank_tab, base_url):
    tab = open_blank_tab()
    tab.page.add_init_script(
        "Object.defineProperty(window, 'localStorage', {get() { throw new DOMException('blocked', 'SecurityError'); }})"
    )
    tab.page.goto(base_url + BASELINE.removeprefix("/"))

    click_text(tab.page, 0)

    assert ticked(tab.page)[0]
    assert progress(tab.page) == f"1 of {ITEMS} done Progress is not saved and resets on reload"


def extrema(png: bytes) -> tuple[int, int]:
    """The darkest and lightest pixels inside the middle half of a box, which holds its tick, if any."""
    image = Image.open(io.BytesIO(png)).convert("L")
    width, height = image.size
    return image.crop((width // 4, height // 4, 3 * width // 4, 3 * height // 4)).getextrema()


def darkest(png: bytes) -> int:
    return extrema(png)[0]


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_print_shows_each_tick_and_hides_the_reset_button(open_blank_tab, base_url, scheme):
    page = open_blank_tab(scheme=scheme).page
    page.add_init_script(f"localStorage.setItem('theme', '{scheme}')")
    page.goto(base_url + BASELINE.removeprefix("/"))
    click_text(page, 0)

    page.emulate_media(media="print")

    assert darkest(boxes(page).nth(0).screenshot()) < 80, "the ticked box prints no tick"
    assert darkest(boxes(page).nth(1).screenshot()) > 200, "the empty box prints a mark"
    expect(page.get_by_role("button", name="Reset progress")).to_be_hidden()
    status = page.locator(".g-checklist__status")
    expect(status).to_have_text(f"1 of {ITEMS} done")
    separator = status.evaluate("status => getComputedStyle(status, '::after').content")
    assert separator in ("none", "normal"), f"the printed line ends with {separator}, a separator for a hidden button"


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_windows_high_contrast_shows_each_tick(open_blank_tab, base_url, scheme):
    page = open_blank_tab(scheme=scheme).page
    page.add_init_script(f"localStorage.setItem('theme', '{scheme}')")
    page.goto(base_url + BASELINE.removeprefix("/"))
    page.emulate_media(forced_colors="active")
    click_text(page, 0)

    def ink(index: int) -> int:
        low, high = extrema(boxes(page).nth(index).screenshot(animations="disabled"))
        return high - low

    assert ink(0) > 120, "a ticked box draws no tick in forced colors"
    assert ink(1) < 40, "an empty box draws a mark in forced colors"
    edge = boxes(page).first.evaluate("box => [getComputedStyle(box).borderTopColor, getComputedStyle(box).borderTopStyle]")
    text = page.locator("article .typography h1").evaluate("h1 => getComputedStyle(h1).color")
    assert edge == [text, "solid"], f"the ticked box's edge is {edge}, not CanvasText {text}"


def test_copied_markdown_shows_each_tick(open_tab):
    tab = open_tab(BASELINE)
    tab.page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    click_text(tab.page, 0)

    tab.page.get_by_role("button", name="Copy page as Markdown").click()
    expect(tab.page.locator(".g-copy-page__status")).to_have_text("Page copied as Markdown")
    markdown = tab.page.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n")

    assert "\n- [x] Prove your MCP server design" in markdown
    assert "\n- [ ] Separate read-only tools" in markdown
    assert " done" not in markdown and "Reset progress" not in markdown


@pytest.fixture
def phone(browser: Browser, base_url: str) -> Iterator[Page]:
    """A phone page with touch, which open_tab's contexts lack. Like them, it blocks every other host."""
    origin = "{0.scheme}://{0.netloc}/".format(urlsplit(base_url))
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin) else route.abort())
    yield context.new_page()
    context.close()


def test_a_tap_on_an_item_ticks_it_on_a_phone(phone, base_url):
    phone.goto(base_url + BASELINE.removeprefix("/"))

    rows(phone).nth(0).tap(position={"x": 60, "y": 10})
    boxes(phone).nth(1).tap()

    assert ticked(phone)[:3] == [True, True, False]
    assert progress(phone) == f"2 of {ITEMS} done"
