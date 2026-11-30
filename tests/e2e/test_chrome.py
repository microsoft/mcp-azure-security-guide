"""The page chrome: the specification bar's gradient, the home page's credits, and the end of each page."""

from __future__ import annotations

import io
import re
from urllib.parse import urlsplit

import pytest
from PIL import Image
from playwright.sync_api import Page, expect
from properdocs.utils.meta import get_data

import sitefacts

# The dismiss icon and both focus rings keep the text's 4.5:1, a margin over the 3:1 that WCAG asks of them.
TEXT = 4.5
RISKS = sitefacts.data("risks")["risks"]
PAGER_PAGES = ["/start/", sitefacts.risk_page("MCP01"), sitefacts.risk_page("MCP10"), "/adoption/build/tool-design/"]
# A heading's text without its permalink.
TITLE = "h => [...h.childNodes].filter((n) => !n.classList?.contains('headerlink')).map((n) => n.textContent).join('').trim()"
# Each width range's narrowest end, where the dismiss button sits closest to the orchid stop, and common widths.
BAR_WIDTHS = [320, 368, 375, 384, 390, 640, 768, 864, 1280, 1920]
# The bar's text and dismiss icon made transparent, so a screenshot shows only the pixels behind them.
BAR_BACKGROUND_ONLY = """
.g-announce, .g-announce * { color: transparent !important; text-decoration-color: transparent !important; }
.g-announce svg { visibility: hidden !important; }
.g-specbar > ::before { color: transparent !important; }
"""
# Each visible glyph of the bar's text, each item's separator, and the dismiss icon: a box in the viewport and the
# color drawn there.
BAR_PARTS = """bar => {
  const glyphs = [];
  const texts = document.createTreeWalker(bar.querySelector(".g-specbar"), NodeFilter.SHOW_TEXT);
  for (let text = texts.nextNode(); text; text = texts.nextNode()) {
    if (!text.parentElement.checkVisibility()) continue;
    const color = getComputedStyle(text.parentElement).color;
    for (let i = 0; i < text.data.length; i++) {
      if (/\\s/.test(text.data[i])) continue;
      const range = document.createRange();
      range.setStart(text, i);
      range.setEnd(text, i + 1);
      for (const box of range.getClientRects()) {
        if (box.width) glyphs.push({what: `"${text.data[i]}"`, x: box.left, y: box.top, w: box.width, h: box.height,
                                    color});
      }
    }
  }
  const items = [...bar.querySelectorAll(".g-specbar > *")].filter((item) => item.checkVisibility());
  const separators = items.map((item) => {
    const box = item.getClientRects()[0];
    const dot = parseFloat(getComputedStyle(item, "::before").width);
    return {what: "separator", x: box.left + dot / 2 - 3, y: box.top + 4, w: 6, h: box.height - 8,
            color: getComputedStyle(item, "::before").color};
  });
  const button = bar.querySelector(".g-announce__dismiss");
  const icon = button.querySelector("svg").getBoundingClientRect();
  return {
    box: bar.getBoundingClientRect().toJSON(),
    text: [...glyphs, ...separators],
    icon: [{what: "dismiss icon", x: icon.left, y: icon.top, w: icon.width, h: icon.height,
            color: getComputedStyle(button).color}],
  };
}"""
RINGS = {"focus ring on What's new": ".g-specbar__link", "focus ring on the dismiss button": ".g-announce__dismiss"}
FOCUS_RING = """element => {
  const box = element.getBoundingClientRect();
  const style = getComputedStyle(element);
  return {focused: document.activeElement === element, x: box.left, y: box.top, w: box.width, h: box.height,
          color: style.outlineColor, width: parseFloat(style.outlineWidth), offset: parseFloat(style.outlineOffset)};
}"""


def rgba(css: str) -> tuple[float, float, float, float]:
    """A computed color: rgb(), rgba(), or the color(srgb ...) that a color-mix() computes to."""
    numbers = [float(n) for n in re.findall(r"[\d.]+", css)]
    if css.startswith("color(srgb"):
        return numbers[0] * 255, numbers[1] * 255, numbers[2] * 255, numbers[3] if len(numbers) > 3 else 1.0
    return numbers[0], numbers[1], numbers[2], numbers[3] if len(numbers) > 3 else 1.0


def luminance(rgb: tuple[float, ...]) -> float:
    linear = [c / 255 / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in rgb[:3]]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast(color: tuple[float, float, float, float], behind: tuple[int, ...]) -> float:
    *rgb, alpha = color
    drawn = [c * alpha + b * (1 - alpha) for c, b in zip(rgb, behind)]
    high, low = sorted((luminance(drawn), luminance(behind)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def lowest(background: Image.Image, origin: tuple[float, float], pixels, color: str) -> float:
    paint, image = rgba(color), background.load()
    return min(
        (contrast(paint, image[x, y]) for x, y in pixels if 0 <= x < background.width and 0 <= y < background.height),
        default=99.0,
    )


def box_pixels(part: dict, origin: tuple[float, float]):
    x0, y0 = int(part["x"] - origin[0]), int(part["y"] - origin[1])
    return ((x, y) for y in range(y0, y0 + max(1, round(part["h"]))) for x in range(x0, x0 + max(1, round(part["w"]))))


def ring_pixels(ring: dict, origin: tuple[float, float]):
    """The band the outline paints: from outline-offset outside the border box to offset plus width."""
    inner, outer = ring["offset"], ring["offset"] + ring["width"]
    left, top = ring["x"] - origin[0], ring["y"] - origin[1]
    for y in range(int(top - outer), int(top + ring["h"] + outer)):
        for x in range(int(left - outer), int(left + ring["w"] + outer)):
            if not (left - inner <= x < left + ring["w"] + inner and top - inner <= y < top + ring["h"] + inner):
                yield x, y


def tab_to(page: Page, selector: str) -> bool:
    page.evaluate("() => { document.body.tabIndex = -1; document.body.focus(); }")
    for _ in range(10):
        page.keyboard.press("Tab")
        if page.evaluate("(selector) => document.activeElement === document.querySelector(selector)", selector):
            return True
    return False


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", BAR_WIDTHS)
def test_specification_bar_text_icon_and_focus_rings_stand_out_from_the_pixels_behind_them(open_tab, width, scheme):
    page = open_tab("/", width=width, height=700, scheme=scheme).page
    page.evaluate("() => document.fonts.ready")
    bar = page.locator("aside.g-announce")
    parts = bar.evaluate(BAR_PARTS)
    box = parts["box"]
    clip = {"x": 0, "y": max(0, box["y"] - 8), "width": width, "height": box["height"] + 16}
    origin = (clip["x"], clip["y"])
    style = page.add_style_tag(content=BAR_BACKGROUND_ONLY)
    background = Image.open(io.BytesIO(page.screenshot(clip=clip))).convert("RGB")
    style.evaluate("style => style.remove()")

    found = {}
    for part in parts["text"] + parts["icon"]:
        value = lowest(background, origin, box_pixels(part, origin), part["color"])
        found[part["what"]] = min(value, found.get(part["what"], value))
    for name, selector in RINGS.items():
        assert tab_to(page, selector), f"Tab does not reach {selector}"
        ring = page.locator(selector).evaluate(FOCUS_RING)
        found[name] = lowest(background, origin, ring_pixels(ring, origin), ring["color"])

    low = {what: f"{value:.2f}:1" for what, value in found.items() if value < TEXT}
    assert parts["text"], "the bar shows no text"
    assert not low, f"at {width} px in the {scheme} scheme these parts of the bar fall short of {TEXT}:1: {low}"


def test_home_page_ends_by_crediting_each_author_once_in_its_contributors_list(open_tab):
    page = open_tab("/").page
    authors = [name.strip() for name in sitefacts.config()["site_author"].split(",")]

    lead = page.locator("h2#contributors + p")
    items = page.locator("h2#contributors ~ ul").first.get_by_role("listitem")
    marks = items.get_by_role("link").evaluate_all(
        "links => links.map((link) => getComputedStyle(link, '::before').maskImage !== 'none')"
    )
    expect(lead).to_have_text("This guide was created and maintained by:")
    expect(items).to_have_text([f"{authors[0]} - Author", f"{authors[1]} - Co-author"])
    assert [link.get_attribute("href") for link in items.get_by_role("link").all()] == [
        "https://github.com/dbarkol",
        "https://github.com/Jitha-afk",
    ]
    assert marks == [True, True], "each author's link should start with the GitHub mark"
    text = page.locator("body").inner_text()
    assert {name: text.count(name) for name in authors} == dict.fromkeys(authors, 1), "the footer credits them again"
    expect(page.locator(".g-footer__credit")).to_have_count(0)
    expect(page.locator("#bottom-navigation")).to_have_count(0)


@pytest.mark.parametrize("path", ["/start/", sitefacts.risk_page("MCP03"), "/adoption/deployment-architecture/"])
def test_inner_pages_keep_the_footer_credit(open_tab, path):
    page = open_tab(path).page

    expect(page.locator("footer .g-footer__credit")).to_have_text(f"Built by {sitefacts.config()['site_author']}")


@pytest.mark.parametrize("risk", RISKS, ids=[risk["id"] for risk in RISKS])
def test_risk_page_ends_without_a_way_back_and_lists_its_documented_cases_once(open_tab, risk):
    page = open_tab(sitefacts.risk_page(risk["id"])).page
    incidents = sitefacts.page_path("mcp/incidents.md")

    lists = page.locator("main article").get_by_text(re.compile(r"^Documented cases:"))
    hrefs = lists.first.locator("a[href]").evaluate_all("links => links.map((link) => link.href)")
    related = page.get_by_role("navigation", name="Related pages").locator("a[href]")
    related_hrefs = related.evaluate_all("links => links.map((link) => link.href)")
    expect(page.get_by_role("link", name=re.compile(r"^Back to\b"))).to_have_count(0)
    expect(lists).to_have_count(1)
    assert [sitefacts.page_of(href) == incidents and href.rsplit("#", 1)[-1] for href in hrefs] == risk["incidents"]
    assert not [href for href in related_hrefs if sitefacts.page_of(href) == incidents], "the page end repeats the cases"


# A label in Related pages: its text, where it links, how it is drawn, and whether the keyboard focuses it.
RELATED_LABEL = """label => {
  const link = label.querySelector("a"), style = getComputedStyle(link || label);
  return {text: label.textContent.trim(), href: link && link.href, focus: !!link && link.matches(":focus-visible"),
          look: [style.color, style.fontWeight, style.fontSize, style.textDecorationLine]};
}"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_related_pages_labels_link_their_whole_tables_and_are_drawn_alike(open_tab, scheme):
    page = open_tab(sitefacts.risk_page("MCP01"), scheme=scheme).page
    page.add_style_tag(content="*, ::before, ::after { transition: none !important; }")
    labels = page.get_by_role("navigation", name="Related pages").locator("dt").all()

    rest = [label.evaluate(RELATED_LABEL) for label in labels]
    assert [label["text"] for label in rest] == ["Related risks", "OWASP framework crosswalk"]
    assert [(sitefacts.page_of(label["href"] or ""), urlsplit(label["href"] or "").fragment) for label in rest] == [
        (sitefacts.page_path("mcp/index.md"), "risk-matrix"),
        (sitefacts.page_path("mcp/crosswalk.md"), ""),
    ], "each label should link the whole table its row comes from"
    focused, hovered = [], []
    for label in labels:
        label.get_by_role("link").focus()
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        focused.append(label.evaluate(RELATED_LABEL))
    page.evaluate("() => document.activeElement.blur()")
    for label in labels:
        label.get_by_role("link").hover()
        hovered.append(label.evaluate(RELATED_LABEL)["look"])

    assert all(label["focus"] for label in focused), f"Tab does not focus each label: {focused}"
    focused = [label["look"] for label in focused]
    for state, looks in {"at rest": [label["look"] for label in rest], "focused": focused, "hovered": hovered}.items():
        assert len({tuple(look) for look in looks}) == 1, f"{state}, the labels are drawn differently: {looks}"
    assert rest[0]["look"][3] == "none", f"a label is underlined at rest: {rest[0]}"
    for state, looks in {"focused": focused, "hovered": hovered}.items():
        assert looks[0][3] == "underline", f"{state}, a label has no underline: {looks}"
        assert looks[0][0] != rest[0]["look"][0], f"{state}, a label keeps its muted color: {looks}"


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_related_pages_labels_show_they_are_links_on_a_touch_screen(open_tab, scheme):
    page = open_tab(
        sitefacts.risk_page("MCP01"), width=390, height=844, scheme=scheme, is_mobile=True, has_touch=True
    ).page
    labels = page.get_by_role("navigation", name="Related pages").locator("dt").all()
    looks = [label.evaluate(RELATED_LABEL)["look"] for label in labels]

    assert len(labels) == 2 and len({tuple(look) for look in looks}) == 1, f"the labels are drawn differently: {looks}"
    assert looks[0][3] == "underline", f"a touch screen cannot hover, so a label must look like a link at rest: {looks}"


# The space a reader sees above and below the pager, with the feedback row shown or hidden: from the last ink of the
# page (its last line of text, or the bottom of its last box with a fill, an edge, or an image), or of the feedback row
# once the reader allows analytics, down to the pager's first ink, and from the pager's last ink down to the first line
# of the footer's text. A margin under the page's last block is space the reader sees, so it counts.
PAGER_SPACE = """(feedback) => {
  document.querySelectorAll("form.g-feedback").forEach((form) => { form.hidden = !feedback; });
  const clear = (color) => color === "transparent" || /[,\\/] 0\\)$/.test(color);
  const ink = (root) => {
    const tops = [], bottoms = [];
    const mark = (top, bottom) => { tops.push(top); bottoms.push(bottom); };
    const nodes = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    for (let node = nodes.nextNode(); node; node = nodes.nextNode()) {
      const element = node.nodeType === Node.TEXT_NODE ? node.parentElement : node;
      if (!element.checkVisibility({opacityProperty: true, visibilityProperty: true})) continue;
      if (node !== element) {
        const range = document.createRange();
        range.selectNodeContents(node);
        for (const box of range.getClientRects()) if (node.data.trim() && box.width > 1) mark(box.top, box.bottom);
        continue;
      }
      const style = getComputedStyle(element), box = element.getBoundingClientRect();
      const edge = (side) => parseFloat(style[`border${side}Width`]) > 0 && !clear(style[`border${side}Color`]);
      if (box.width <= 1 || box.height <= 1) continue;
      if (["img", "svg"].includes(element.localName) || !clear(style.backgroundColor)
          || ["Right", "Bottom", "Left"].some(edge)) mark(box.top, box.bottom);
      else if (edge("Top")) mark(box.top, box.top + parseFloat(style.borderTopWidth));
    }
    return {top: Math.min(...tops), bottom: Math.max(...bottoms)};
  };
  const content = document.querySelector("article .typography"), form = document.querySelector("form.g-feedback");
  const page = ink(form && form.checkVisibility() ? form : content);
  const pager = ink(document.querySelector("#bottom-navigation"));
  const credit = document.createRange();
  credit.selectNodeContents(document.querySelector("footer .g-footer__credit").firstChild);
  const above = pager.top - page.bottom, below = credit.getClientRects()[0].top - pager.bottom;
  return [above, below, content.lastElementChild.matches("ul, ol")];
}"""


@pytest.mark.parametrize("width", [390, 768, 1280])
def test_pager_sits_nearer_the_page_it_continues_than_the_footer(open_blank_tab, base_url, width):
    page = open_blank_tab(width=width).page
    farther, lists = [], 0
    for path in sitefacts.nav_pages()[1:]:
        page.goto(base_url + path.removeprefix("/"))
        page.evaluate("() => document.fonts.ready")
        for row in ("without", "with"):
            above, below, ends_in_list = page.evaluate(PAGER_SPACE, row == "with")
            lists += ends_in_list
            if above >= below:
                farther.append(f"{path} {row} the feedback row: {above:.0f} px under the page, {below:.0f} px over the footer")
    assert lists, "no page ends in a list, the case this test guards"
    assert not farther, f"at {width} px the pager sits nearer the footer than the page it continues on {farther}"


def summary(path: str) -> str:
    """The reason a pager card gives for its page: the risk's summary in risks.yml, or the page's front matter."""
    risk = next((risk for risk in RISKS if sitefacts.page_path(risk["page"]) == path), None)
    if risk:
        return risk["summary"]
    doc = next(doc for doc in re.findall(r"[\w/-]+\.md", str(sitefacts.config()["nav"])) if sitefacts.page_path(doc) == path)
    return get_data((sitefacts.DOCS / doc).read_text(encoding="utf-8"))[1]["summary"]


@pytest.mark.parametrize("width", [390, 1280])
@pytest.mark.parametrize("path", PAGER_PAGES)
def test_page_ends_with_a_named_card_for_the_next_page_that_gives_its_summary(open_tab, path, width):
    pages = sitefacts.nav_pages()
    following = pages[pages.index(path) + 1]
    title = open_tab(following).page.locator("h1").first.evaluate(TITLE)
    pager = open_tab(path, width=width).page.locator("#bottom-navigation")

    card = pager.get_by_role("link", name=f"Next: {title}", exact=True)
    expect(card).to_have_count(1)
    expect(card).to_have_accessible_description(" ".join(summary(following).split()))
    expect(pager.get_by_role("link", name=re.compile(r"^Next: "))).to_have_count(1)


# The next-page card's reason: whether any of it is hidden, and whether it spills out of the card.
REASON_CLIPPED = """reason => {
  const box = reason.getBoundingClientRect(), card = reason.closest("a").getBoundingClientRect();
  return reason.scrollHeight > reason.clientHeight || reason.scrollWidth > reason.clientWidth
    || box.bottom > card.bottom || box.right > card.right;
}"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", [390, 768, 1280])
def test_next_page_card_shows_its_whole_reason_on_every_page(open_blank_tab, base_url, width, scheme):
    page = open_blank_tab(width=width, scheme=scheme).page
    clipped, carded = [], []
    for path in sitefacts.nav_pages():
        page.goto(base_url + path.removeprefix("/"))
        reason = page.locator("#bottom-navigation .g-pager__reason")
        if reason.count():
            carded.append(path)
            if reason.evaluate(REASON_CLIPPED):
                clipped.append(path)

    assert carded == sitefacts.nav_pages()[1:-1], "a page between home and the last page has no next card"
    assert not clipped, f"at {width} px in the {scheme} scheme the next card cuts its reason short on {clipped}"


ISO_DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}\b")
# The pages whose next card gives a reason that holds a date.
DATED_REASONS = [
    path
    for path, following in zip(sitefacts.nav_pages()[1:-1], sitefacts.nav_pages()[2:])
    if ISO_DATE.search(summary(following))
]
# Each date in the reason whose characters a line break splits.
SPLIT_DATES = r"""reason => {
  const split = [];
  const texts = document.createTreeWalker(reason, NodeFilter.SHOW_TEXT);
  for (let text = texts.nextNode(); text; text = texts.nextNode()) {
    for (const date of text.data.matchAll(/\b\d{4}-\d{2}-\d{2}\b/g)) {
      const range = document.createRange();
      range.setStart(text, date.index);
      range.setEnd(text, date.index + date[0].length);
      if (new Set([...range.getClientRects()].map((box) => Math.round(box.top))).size > 1) split.push(date[0]);
    }
  }
  return split;
}"""


@pytest.mark.parametrize("path", DATED_REASONS)
def test_next_page_card_keeps_each_date_of_its_reason_on_one_line(open_tab, path):
    page = open_tab(path, width=320).page
    reason = page.locator("#bottom-navigation .g-pager__reason")

    split = {}
    for width in (320, 360, 375, 390, 414, 768, 1024):
        page.set_viewport_size({"width": width, "height": 800})
        if dates := reason.evaluate(SPLIT_DATES):
            split[width] = dates
    assert ISO_DATE.search(reason.inner_text()), "the reason shows no date"
    assert not split, f"the next card on {path} breaks these dates at their hyphens: {split}"
