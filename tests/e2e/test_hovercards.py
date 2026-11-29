from __future__ import annotations

import re
from collections.abc import Callable, Iterator

import pytest
from playwright.sync_api import Browser, Locator, Page, Playwright, expect

import sitefacts
from conftest import new_blank_tab

RISK = sitefacts.risk_page("MCP01")
RISK_SOURCE = sitefacts.DOCS / "mcp" / "mcp01-token-mismanagement.md"
MANY_BADGES = sitefacts.risk_page("MCP07")
COMPONENTS = "/reference/components/"
TERMS = dict(re.findall(r"^\*\[([^\]]+)\]: (.+)$", (sitefacts.DOCS / "includes" / "abbreviations.md").read_text("utf-8"), re.M))
CAPABILITIES = {cap["id"]: cap for cap in sitefacts.data("azure_services")["capabilities"]}
# A browser without CSS anchor positioning, where guide.js places each card itself: CSS.supports denies it and the
# stylesheet's anchored placement, including its flip fallback, is switched off.
NO_ANCHOR_POSITIONING = """{
  const supports = CSS.supports.bind(CSS);
  CSS.supports = (...query) => !query.join(":").includes("position-area") && supports(...query);
  addEventListener("DOMContentLoaded", () => document.head.append(Object.assign(document.createElement("style"), {
    textContent: ".g-hovercard[popover] { position-area: none !important; justify-self: auto !important;"
      + " position-try-fallbacks: none !important; }",
  })));
}"""
IS_OPEN = "card => card.matches(':popover-open')"
BOX = "element => { const box = element.getBoundingClientRect(); return [box.left, box.top, box.right, box.bottom]; }"
# Waits until a card sits where the reader sees it: guide.js places it in the frame after it opens, before that frame
# paints, and it then grows into place.
SETTLED = """card => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))
  .then(() => Promise.all(card.getAnimations().map((animation) => animation.finished)))"""
# Whether the card is what a reader sees at its center, so no scroll box clips it and nothing covers it.
ON_TOP = """card => {
  const box = card.getBoundingClientRect();
  return card.contains(document.elementFromPoint((box.left + box.right) / 2, (box.top + box.bottom) / 2));
}"""
PAGE_SHAPE = """() => [document.documentElement.scrollHeight, document.documentElement.scrollWidth,
  ...[...document.querySelectorAll("article h2, article table")].map((element) => element.getBoundingClientRect().top)]"""
# The pages whose Markdown uses an abbreviation or writes a [trigger]^[card].
TERM_PAGES = sorted(
    path.relative_to(sitefacts.DOCS).as_posix()
    for path in sitefacts.DOCS.rglob("*.md")
    if path.parent.name != "includes"
    and re.search(rf"\b(?:{'|'.join(map(re.escape, TERMS))})\b|\]\^\[", path.read_text("utf-8"))
)
# The text of each term or Markdown card whose block, without its cards, already holds that text.
REPEATED_EXPANSIONS = """() => {
  const words = (text) => text.split(/\\s+/).join(" ").trim().toLowerCase();
  return [...document.querySelectorAll("article .g-hovercard__trigger:not(.g-badge__label)")].flatMap((trigger) => {
    const block = trigger.closest("p, li, dt, dd, td, th, caption, figcaption, h1, h2, h3, h4, h5, h6");
    const card = words(trigger.nextElementSibling.textContent);
    if (!block) return [];
    const copy = block.cloneNode(true);
    copy.querySelectorAll(".g-hovercard").forEach((other) => other.remove());
    return words(copy.textContent).includes(card) ? [`${trigger.textContent} (${card})`] : [];
  });
}"""
# The terms in the article's link text that neither that link nor any text outside the links spells out, as the full
# expansion or as "(TERM)" right after a word of it; a card's text counts.
TERMS_ONLY_IN_LINKS = """(terms) => {
  const article = document.querySelector("article");
  const words = (text) => text.split(/\\s+/).join(" ").trim().toLowerCase();
  const links = [...article.querySelectorAll("a")].filter((link) => !link.closest(".g-hovercard"));
  const copy = article.cloneNode(true);
  copy.querySelectorAll("a").forEach((link) => { if (!link.closest(".g-hovercard")) link.remove(); });
  const rest = words(copy.textContent);
  const spellsOut = (text, term, expansion) => text.includes(expansion) || [...text.matchAll(
    new RegExp(`([\\\\w-]+)\\\\s*\\\\(${term.toLowerCase()}\\\\)`, "g"))].some((found) => expansion.split(" ").includes(found[1]));
  return Object.entries(terms).filter(([term, expansion]) => {
    const used = new RegExp(`\\\\b${term}\\\\b`);
    const lower = expansion.toLowerCase();
    return !spellsOut(rest, term, lower)
      && links.some((link) => used.test(link.textContent) && !spellsOut(words(link.textContent), term, lower));
  }).map(([term]) => term);
}"""
# The edge of its card that the enter animation grows from.
GROWS_FROM = """card => {
  const y = parseFloat(getComputedStyle(card).transformOrigin.split(" ")[1]);
  return y <= 1 ? "top" : Math.abs(y - card.offsetHeight) <= 1 ? "bottom" : `${y} px of ${card.offsetHeight} px`;
}"""
# Each card trigger whose next character is closing punctuation that a line break has put on a later line.
PUNCTUATION_ON_A_NEW_LINE = """() => {
  const article = document.querySelector("article");
  const texts = [];
  const walker = document.createTreeWalker(article, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) texts.push(walker.currentNode);
  return [...article.querySelectorAll(".g-hovercard__trigger")].flatMap((trigger) => {
    const card = trigger.nextElementSibling;
    const lines = trigger.getClientRects();
    const next = texts.find((text) => text.data && !card.contains(text)
      && card.compareDocumentPosition(text) & Node.DOCUMENT_POSITION_FOLLOWING);
    if (!lines.length || !next || !/^[)\\].,;:!?]/.test(next.data)) return [];
    const range = document.createRange();
    range.setStart(next, 0);
    range.setEnd(next, 1);
    const mark = range.getClientRects()[0];
    return mark && mark.top >= lines[lines.length - 1].bottom - 1 ? [trigger.textContent.trim() + next.data[0]] : [];
  });
}"""


@pytest.fixture(scope="module", params=["chromium", "webkit"])
def engine(request: pytest.FixtureRequest, playwright: Playwright) -> Iterator[Browser]:
    browser = getattr(playwright, request.param).launch()
    yield browser
    browser.close()


@pytest.fixture
def open_page(engine: Browser, base_url: str) -> Iterator[Callable[..., Page]]:
    pages: list[Page] = []

    def open_page(path: str, *, script: str | None = None, **options) -> Page:
        page = new_blank_tab(engine, base_url, **options).page
        pages.append(page)
        if script:
            page.add_init_script(script)
        page.goto(base_url + path.removeprefix("/"))
        return page

    yield open_page
    for page in pages:
        page.context.close()


def card_of(trigger: Locator) -> Locator:
    return trigger.page.locator(f"[id='{trigger.get_attribute('popovertarget')}']")


def is_open(card: Locator) -> bool:
    return card.evaluate(IS_OPEN)


def first_status_in_a_table() -> dict:
    """The capability of the first status badge on the risk page, which sits in its first status table."""
    return CAPABILITIES[re.search(r"\[\[status:([\w-]+)\]\]", RISK_SOURCE.read_text("utf-8"))[1]]


def test_keyboard_focus_opens_a_card_and_escape_closes_it(open_page, engine):
    page = open_page(RISK)
    cap = page.locator("li .g-cap", has=page.locator(".g-hovercard__note")).first
    trigger, card = cap.locator(".g-badge__label"), card_of(cap.locator(".g-badge__label"))
    cap.locator(".g-cap__name").focus()

    page.keyboard.press("Tab")
    assert trigger.evaluate("trigger => trigger === document.activeElement")
    expect(card).to_be_visible()
    page.keyboard.press("Escape")
    assert not is_open(card)
    assert trigger.evaluate("trigger => trigger === document.activeElement")

    # Safari leaves links out of the Tab order unless the reader turns them on, so only Chromium tabs into the card.
    if engine.browser_type.name == "chromium":
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        page.keyboard.press("Tab")
        assert card.locator("a").evaluate("link => link === document.activeElement") and is_open(card)
        page.keyboard.press("Tab")
        assert not card.evaluate("card => card.contains(document.activeElement)")
        assert not is_open(card)


def test_a_screen_reader_hears_the_card_as_the_badges_description(open_page):
    page = open_page(RISK)
    cap = first_status_in_a_table()
    trigger = page.locator("td .g-badge__label").first

    expect(trigger).to_have_accessible_description(re.compile(rf"^Checked {cap['checked']} · Source page"))


def test_hovering_a_badge_shows_its_checked_date_and_source_from_the_data(open_page):
    page = open_page(RISK)
    cap = first_status_in_a_table()
    trigger = page.locator("td .g-badge__label").first
    card = card_of(trigger)

    trigger.hover()
    expect(card).to_be_visible()
    assert card.locator("time").inner_text() == str(cap["checked"])
    assert card.locator("a").get_attribute("href") == cap["source"]
    assert " ".join(cap.get("note", "").split()) in " ".join(card.inner_text().split())
    page.mouse.move(0, 0)
    expect(card).to_be_hidden()


def test_a_tap_opens_a_card_and_a_tap_outside_closes_it(open_page):
    page = open_page(MANY_BADGES, width=390, height=844, has_touch=True)
    trigger = page.locator(".g-cap .g-badge__label").first
    card = card_of(trigger)

    trigger.tap()
    expect(card).to_be_visible()
    page.touchscreen.tap(5, 400)
    expect(card).to_be_hidden()


# Chromium focuses a badge on a click, so a press inside its card moves the focus, and the card must keep it.
@pytest.mark.parametrize("leave", ["Escape", "a click outside", "Tab"])
def test_a_clicked_card_stays_open_while_a_reader_selects_its_date_until_the_reader_leaves(open_tab, leave):
    page = open_tab(RISK).page
    checked = str(first_status_in_a_table()["checked"])
    trigger = page.locator("td .g-badge__label").first
    card = card_of(trigger)

    trigger.click()
    date = card.locator("time").bounding_box()
    middle = date["y"] + date["height"] / 2
    page.mouse.move(date["x"] - 2, middle)
    page.mouse.down()
    page.mouse.move(date["x"] + date["width"] + 2, middle, steps=4)
    page.mouse.up()

    assert is_open(card), "a press inside the card closed it"
    assert checked in page.evaluate("() => getSelection().toString()"), "the drag selected no date"
    assert not page.evaluate("() => document.activeElement.matches(':focus-visible')"), "the press drew a focus ring"
    if leave == "Escape":
        page.keyboard.press("Escape")
        assert trigger.evaluate("trigger => trigger === document.activeElement"), "Escape left the focus off the badge"
    elif leave == "a click outside":
        page.mouse.click(2, 400)
    else:
        for _ in range(3):
            page.keyboard.press("Tab")
            if not card.evaluate("card => card.contains(document.activeElement)"):
                break
    expect(card).to_be_hidden()


@pytest.mark.parametrize("positioning", ["anchored", "placed by guide.js"])
def test_cards_stay_inside_a_phone_screen_and_on_top_of_scrolling_tables(open_page, positioning):
    script = NO_ANCHOR_POSITIONING if positioning != "anchored" else None
    page = open_page(MANY_BADGES, width=390, height=844, has_touch=True, script=script)
    outside = []
    for trigger in page.locator(".g-badge__label.g-hovercard__trigger").all()[:12]:
        trigger.scroll_into_view_if_needed()
        trigger.tap()
        card = card_of(trigger)
        expect(card).to_be_visible()
        card.evaluate(SETTLED)
        left, top, right, bottom = card.evaluate(BOX)
        anchor_top, anchor_bottom = trigger.evaluate(BOX)[1::2]
        clear = bottom <= anchor_top + 1 or top >= anchor_bottom - 1
        if left < 0 or right > 390 or not clear or not card.evaluate(ON_TOP):
            outside.append((trigger.inner_text(), [round(left), round(top), round(right), round(bottom)]))
        page.keyboard.press("Escape")
    assert not outside, f"at 390 px these cards leave the screen, cover their badge, or sit under the page: {outside}"


def test_opening_a_card_moves_nothing_on_the_page(open_page):
    page = open_page(RISK)
    trigger = page.locator("td .g-badge__label").first
    trigger.scroll_into_view_if_needed()
    before = page.evaluate(PAGE_SHAPE)

    trigger.click()
    expect(card_of(trigger)).to_be_visible()
    assert page.evaluate(PAGE_SHAPE) == before


def test_an_abbreviation_opens_a_card_with_its_expansion(open_page):
    page = open_page("/whats-new/")
    trigger = page.locator(".g-hovercard__trigger:not(.g-badge__label)").first
    term = trigger.inner_text()
    card = card_of(trigger)

    trigger.hover()
    expect(card).to_be_visible()
    assert term in TERMS
    assert card.inner_text() == TERMS[term]
    assert page.locator("article abbr").count() == 0


def test_a_markdown_hover_card_opens_on_keyboard_focus(open_page):
    written = re.search(r"\[opaque state handle\]\^\[([^\]]+)\]", (sitefacts.DOCS / "reference" / "components.md").read_text("utf-8"))[1]
    page = open_page(COMPONENTS)
    trigger = page.get_by_role("button", name="opaque state handle")
    card = card_of(trigger)

    trigger.focus()
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Tab")
    expect(card).to_be_visible()
    assert card.inner_text() == written


def test_reduced_motion_opens_a_card_without_its_animation(open_page):
    page = open_page(RISK, reduced_motion="reduce")
    trigger = page.locator("td .g-badge__label").first

    trigger.click()
    assert card_of(trigger).evaluate("card => getComputedStyle(card).animationName") == "none"


def test_print_shows_the_checked_date_and_note_but_not_the_source_link(open_page):
    page = open_page(RISK)
    page.emulate_media(media="print")
    cap = first_status_in_a_table()
    card = card_of(page.locator("td .g-badge__label").first)
    noted = page.locator("li .g-cap .g-hovercard", has=page.locator(".g-hovercard__note")).first

    expect(card).to_be_visible()
    assert card.inner_text().strip() == f"Checked {cap['checked']}"
    expect(card.locator("a")).to_be_hidden()
    expect(noted.locator(".g-hovercard__note")).to_be_visible()


def test_no_badge_prints_a_checked_date_on_the_page(open_tab, sitemap_page):
    text = open_tab(sitemap_page).page.locator("article").first.inner_text()

    assert not re.search(r"checked \d{4}-\d{2}-\d{2}", text, re.I), f"{sitemap_page} prints a checked date"


def test_no_term_card_repeats_an_expansion_its_block_already_spells_out(open_tab, sitemap_page):
    repeated = open_tab(sitemap_page).page.evaluate(REPEATED_EXPANSIONS)

    assert not repeated, f"{sitemap_page}: these cards repeat their block, and print and Copy page double them: {repeated}"


def test_every_term_in_link_text_has_its_expansion_on_the_page_outside_a_link(open_tab, sitemap_page):
    unexplained = open_tab(sitemap_page).page.evaluate(TERMS_ONLY_IN_LINKS, TERMS)

    assert not unexplained, f"{sitemap_page}: a reader meets these terms only in link text: {unexplained}"


def test_the_status_card_after_a_capability_link_spells_out_a_term_only_its_link_text_holds(open_page):
    page = open_page(RISK, width=390, height=844, has_touch=True)
    link = page.locator("a.g-cap__name", has_text="A2A").first
    trigger = link.locator("xpath=following-sibling::span[contains(@class, 'g-badge')]/button")
    expansion = f"A2A: {TERMS['A2A']}"

    expect(trigger).to_have_accessible_description(re.compile(re.escape(expansion)))
    trigger.scroll_into_view_if_needed()
    trigger.tap()
    expect(card_of(trigger)).to_contain_text(expansion)
    page.keyboard.press("Escape")
    with page.expect_request(link.get_attribute("href")):
        link.tap()


@pytest.mark.parametrize("side", ["above", "below"])
@pytest.mark.parametrize("positioning", ["anchored", "placed by guide.js"])
def test_a_card_grows_from_the_edge_nearest_its_badge(open_page, positioning, side):
    script = NO_ANCHOR_POSITIONING if positioning != "anchored" else None
    page = open_page(MANY_BADGES, width=1280, height=700, script=script)
    triggers = page.locator(".g-cap .g-badge__label.g-hovercard__trigger")
    trigger = triggers.nth(triggers.count() // 2)
    card = card_of(trigger)
    # The badge sits 8 px above the screen's bottom edge, where its card has no room below, or 100 px under its top.
    trigger.evaluate(
        """(trigger, side) => scrollBy({
          top: trigger.getBoundingClientRect().bottom - (side === "above" ? innerHeight - 8 : 100), behavior: "instant" })""",
        side,
    )

    trigger.click()
    page.evaluate("() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)))")
    grows_from = card.evaluate(GROWS_FROM)
    card_box, badge_box = card.evaluate(BOX), trigger.evaluate(BOX)

    assert (card_box[3] <= badge_box[1]) == (side == "above"), f"the card opened {'below' if side == 'above' else 'above'}"
    assert grows_from == ("bottom" if side == "above" else "top")


@pytest.mark.parametrize("doc", TERM_PAGES)
def test_closing_punctuation_never_wraps_away_from_a_card_trigger(open_page, doc):
    page = open_page(sitefacts.page_path(doc))
    wrapped = {}
    for width in (390, 768, 1280, 1600):
        page.set_viewport_size({"width": width, "height": 900})
        wrapped[width] = page.evaluate(PUNCTUATION_ON_A_NEW_LINE)

    assert not any(wrapped.values()), f"{doc}: punctuation starts the line after these triggers: {wrapped}"
