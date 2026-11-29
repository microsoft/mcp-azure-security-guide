from __future__ import annotations

import re
from collections import Counter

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
DIAGRAM_PAGES = [START, sitefacts.page_path("mcp/index.md"), sitefacts.page_path("adoption/deployment-architecture.md")]
# Reference tables that fit the column from a 768 px tablet up without scrolling sideways.
TABLET_TABLES = [sitefacts.page_path("mcp/index.md"), sitefacts.page_path("mcp/crosswalk.md")]
# How many pixels of a table sit outside its horizontal scroll box, hidden until a reader scrolls sideways.
TABLE_HIDDEN_WIDTH = """table => {
  let box = table.parentElement;
  while (box && getComputedStyle(box).overflowX === "visible") box = box.parentElement;
  return box ? Math.max(0, Math.ceil(box.scrollWidth - box.clientWidth)) : 0;
}"""
# The smallest text a diagram may draw, in CSS px, by the drawing that shows: the narrow one on a phone, the wide one
# on a tablet or a desktop.
TEXT_FLOORS = {"narrow": 14, "wide": 11.4}
# The size each text in a drawing renders at: its font size in the drawing's units times the drawing's vertical scale.
TEXT_SIZES = """drawing => [...drawing.querySelectorAll("text, tspan")].map((text) => {
  const scale = text.getScreenCTM();
  return parseFloat(getComputedStyle(text).fontSize) * Math.hypot(scale.c, scale.d);
})"""
# How far a figure's caption and text description reach past the right edge of the column that holds the figure.
# A phone has no scrollbar gutter to hide an overhang in, so any overhang scrolls the page sideways there.
PAST_THE_COLUMN = """figure => {
  const column = figure.parentElement;
  const edge = column.getBoundingClientRect().right - parseFloat(getComputedStyle(column).paddingRight);
  return [...figure.querySelectorAll(".g-diagram__caption, details.g-diagram__desc")].map((part) => ({
    name: part.classList[0],
    px: part.getBoundingClientRect().right - edge,
  }));
}"""
# The computed styles that set one tab apart from another for a sighted reader.
LOOK = """link => ["color", "backgroundColor", "fontWeight", "textDecorationLine", "boxShadow"]
  .map((name) => getComputedStyle(link)[name])"""
# A page whose table of contents lists sections (h2) and their subsections (h3).
TOC_PAGE = sitefacts.page_path("mcp/azure-services.md")
# Resolves once the page and every box around the element have stopped scrolling and every transition under the
# element has run.
SETTLED = """async (element) => {
  const frame = () => new Promise((done) => requestAnimationFrame(done));
  const boxes = [];
  for (let box = element; box; box = box.parentElement) boxes.push(box);
  const where = () => [scrollY, ...boxes.map((box) => box.scrollTop)].join();
  for (let last = "", still = 0; still < 3; ) {
    const now = where();
    still = now === last ? still + 1 : 0;
    last = now;
    await frame();
  }
  await Promise.all(element.getAnimations({subtree: true}).map((animation) => animation.finished));
}"""
# Each table of contents entry: the level of the heading it links, the left edge of its text, and its color.
TOC_ENTRIES = """toc => [...toc.querySelectorAll("a[href^='#']")].map((link) => {
  const text = document.createRange();
  text.selectNodeContents(link);
  return {
    name: link.textContent.trim(),
    level: document.getElementById(decodeURIComponent(link.hash.slice(1)))?.tagName,
    left: Math.round(text.getBoundingClientRect().left),
    color: getComputedStyle(link).color,
  };
})"""
CLICK_PROBLEM = re.compile(r"- (.*(?:intercepts pointer events|outside of the viewport|not visible).*)")
# Widths where the header shows the Menu button: a phone, and a tablet, where the specification bar is wider.
MENU_WIDTHS = [390, 768]
# Each link in the menu: its text, and the computed styles that set it apart from another link or from a label.
MENU_LINKS = """menu => [...menu.querySelectorAll("a[href]")].map((link) => [
  link.textContent.trim(), ...["color", "fontSize", "fontWeight"].map((name) => getComputedStyle(link)[name]),
])"""
# Pages whose sidebar runs past the bottom of a 1280x800 screen: one at rest, and one that the theme scrolls to the
# page's link.
LONG_SIDEBAR_PAGES = [sitefacts.page_path("mcp/index.md"), sitefacts.risk_page("MCP05")]
# Two sections' index pages, a page in a section, one in a nested section, and a section's only page.
SIDEBAR_PAGES = [
    sitefacts.page_path("mcp/index.md"),
    sitefacts.page_path("start/index.md"),
    START,
    sitefacts.page_path("adoption/build/testing.md"),
    sitefacts.page_path("workshop/index.md"),
]
# Each sidebar link: the page it opens, and whether it is drawn on a fill.
SIDEBAR_FILLS = """nav => [...nav.querySelectorAll("a[href]")].map((link) => {
  const fill = getComputedStyle(link).backgroundColor;
  return {href: link.href, filled: !["transparent", "rgba(0, 0, 0, 0)"].includes(fill)};
})"""
# The links under the page to the previous and the next page, which name the page they open.
PREVIOUS_PAGE = re.compile(r"^Previous: ")
NEXT_PAGE = re.compile(r"^Next: ")
# What a reader meets in the page column before the page's title: each control, by its text or else its label, and
# each date.
BEFORE_TITLE = """article => {
  const title = article.querySelector("h1");
  const before = (element) =>
    element.checkVisibility() && title.compareDocumentPosition(element) & Node.DOCUMENT_POSITION_PRECEDING;
  return {
    controls: [...article.querySelectorAll("a[href], button")].filter(before)
      .map((control) => control.innerText.trim() || control.getAttribute("aria-label") || control.title),
    dates: [...article.querySelectorAll("time")].filter(before).map((time) => time.parentElement.innerText.trim()),
  };
}"""
# Widths from a phone to a desktop, on both sides of each width where the specification bar leaves out items.
SPEC_BAR_WIDTHS = [375, 390, 480, 540, 600, 640, 700, 768, 820, 864, 960, 1024, 1280]
# The top of each line of text in the element.
TEXT_LINES = """element => {
  const tops = [];
  const texts = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
  for (let text = texts.nextNode(); text; text = texts.nextNode()) {
    const range = document.createRange();
    range.selectNodeContents(text);
    for (const box of range.getClientRects()) {
      if (box.width && !tops.some((top) => Math.abs(top - box.top) < box.height / 2)) tops.push(Math.round(box.top));
    }
  }
  return tops.sort((a, b) => a - b);
}"""
# The left and right edges of the page column: the article's content box.
COLUMN_EDGES = """article => {
  const box = article.getBoundingClientRect();
  const style = getComputedStyle(article);
  return [box.left + parseFloat(style.paddingLeft), box.right - parseFloat(style.paddingRight)];
}"""
# Where an element's content starts: the previous link draws no edge, so its arrow is what lines up, and its padding
# gives its focus ring room past the column's edge.
CONTENT_LEFT = "element => element.getBoundingClientRect().left + parseFloat(getComputedStyle(element).paddingLeft)"
# Each link that the sidebar shows whole, and that something else covers at a point a reader might click.
COVERED_LINKS = """nav => [...nav.querySelectorAll("a[href]")].flatMap((link) => {
  const box = link.getBoundingClientRect();
  for (let parent = link.parentElement; parent; parent = parent.parentElement) {
    const style = getComputedStyle(parent);
    if (style.overflowX === "visible" && style.overflowY === "visible") continue;
    const edge = parent.getBoundingClientRect();
    if (box.top < edge.top || box.bottom > edge.bottom || box.left < edge.left || box.right > edge.right) return [];
  }
  if (!box.height) return [];
  const x = box.left + box.width / 2;
  const hits = [0.25, 0.5, 0.75].map((share) => document.elementFromPoint(x, box.top + box.height * share));
  const cover = hits.find((hit) => !link.contains(hit));
  const tag = cover && cover.outerHTML.slice(0, cover.outerHTML.indexOf(">") + 1);
  return cover ? [`${link.textContent.trim()} under ${tag}`] : [];
})"""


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


# Whether the hero's Azure tile shows, and whether the head's preload of its logo applies, at the page's current width.
HERO_LOGO = """() => {
  const link = document.querySelector('link[rel="preload"][as="image"][href$="assets/images/azure.svg"]');
  const hero = document.querySelector(".g-hero");
  return {
    preloads: !!link && matchMedia(link.media || "all").matches,
    shows: !!hero && getComputedStyle(hero, "::after").display !== "none",
  };
}"""


def test_home_hero_preloads_its_logo_exactly_where_the_tile_shows(open_tab):
    page = open_tab("/", width=1280, height=800).page
    differ = []
    for width in range(840, 941):
        page.set_viewport_size({"width": width, "height": 800})
        state = page.evaluate(HERO_LOGO)
        if state["preloads"] != state["shows"]:
            differ.append(f"{width} px {state}")

    assert not differ, (
        "the logo preload's media query in extra_head.html and the hero tile's container query in components-a.css "
        "disagree: " + ", ".join(differ)
    )
    inner = open_tab(sitefacts.page_path("start/index.md"), width=1280, height=800).page
    assert not inner.evaluate(HERO_LOGO)["preloads"], "a page without the hero preloads its logo"


@pytest.mark.parametrize(
    ("width", "is_mobile"),
    [(390, False), (390, True), (768, False), (1024, False), (1280, False)],
    ids=["390", "390-mobile", "768", "1024", "1280"],
)
def test_page_does_not_scroll_sideways(open_tab, sitemap_page, width, is_mobile):
    tab = open_tab(sitemap_page, width=width, height=844, is_mobile=is_mobile)

    overflow = tab.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
    kind = "on a phone " if is_mobile else ""
    assert overflow <= 0, f"{sitemap_page} scrolls {overflow} px sideways {kind}at {width} px wide"


@pytest.mark.parametrize("width", [390, 760, 767, 768, 1280])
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


@pytest.mark.parametrize("width", [360, 390])
@pytest.mark.parametrize("path", DIAGRAM_PAGES)
def test_diagram_caption_and_description_stay_in_the_text_column_on_a_phone(open_tab, path, width):
    page = open_tab(path, width=width, height=844).page
    page.evaluate("() => document.querySelectorAll('details.g-diagram__desc').forEach((desc) => { desc.open = true; })")

    over = []
    for figure in page.locator(".g-diagram").all():
        for part in figure.evaluate(PAST_THE_COLUMN):
            if part["px"] > 0.5:
                over.append(f"{figure.get_attribute('id')} {part['name']} runs {part['px']:.0f} px past the text column")
    assert not over, f"on {path} at {width} px " + "; ".join(over)


@pytest.mark.parametrize("width", [390, 1280])
def test_attack_edge_keeps_its_stroke_width_with_another_diagram_on_the_page(open_tab, width):
    page = open_tab(sitefacts.risk_page("MCP01"), width=width, height=844).page
    layout = "narrow" if width == 390 else "wide"
    root = page.locator(f"#diagram-mcp01-attack .g-diagram__art--{layout}")
    edge_w = root.locator("path.dg-edge-attack").first.evaluate("el => parseFloat(getComputedStyle(el).strokeWidth)")
    legend_w = root.locator(".dg-legend line.dg-edge-attack").first.evaluate("el => parseFloat(getComputedStyle(el).strokeWidth)")
    assert edge_w == pytest.approx(1.75), f"at {width} px ({layout}), attack edge stroke-width is {edge_w}, expected 1.75"
    assert legend_w == pytest.approx(1.75), f"at {width} px ({layout}), attack legend stroke-width is {legend_w}, expected 1.75"


def test_standalone_svg_is_readable_in_dark_mode(open_tab):
    page = open_tab("/diagrams/mcp01-solution.svg", width=1280, height=800, scheme="dark").page
    bg, fg = page.evaluate("""() => [
      getComputedStyle(document.documentElement).backgroundColor,
      getComputedStyle(document.querySelector(".dg-elabel-flow text")).fill,
    ]""")

    def lum(css: str) -> float:
        nums = [float(v) for v in re.findall(r"[\d.]+", css)]
        r, g, b = nums[:3]
        a = nums[3] if len(nums) > 3 else 1.0
        comp = [(c * a + 255 * (1 - a)) / 255 for c in (r, g, b)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in comp]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    l_bg, l_fg = lum(bg), lum(fg)
    assert l_bg < 0.05, f"standalone dark SVG root background is {bg} (luminance {l_bg:.3f}), not dark"
    ratio = (max(l_bg, l_fg) + 0.05) / (min(l_bg, l_fg) + 0.05)
    assert ratio >= 4.5, f"standalone dark SVG flow label {fg} on {bg} has contrast {ratio:.2f}:1 (< 4.5:1)"


@pytest.mark.parametrize("width", [768, 1024])
@pytest.mark.parametrize("path", TABLET_TABLES)
def test_reference_table_shows_every_column_without_scrolling_on_a_tablet(open_tab, path, width):
    page = open_tab(path, width=width, height=844).page
    table = page.get_by_role("table").first

    hidden = table.evaluate(TABLE_HIDDEN_WIDTH)
    assert hidden == 0, f"on {path} at {width} px the table hides {hidden} px behind a sideways scroll"


def test_mcp03_attack_diagram_shows_its_wide_drawing_on_a_tablet(open_tab):
    page = open_tab(START, width=768, height=844).page
    figure = page.locator("#diagram-mcp03-attack")

    wide = figure.locator(".g-diagram__art--wide").get_by_role("img")
    narrow = figure.locator(".g-diagram__art--narrow").get_by_role("img")
    assert wide.is_visible() and not narrow.is_visible(), (
        f"on {START} at 768 px the MCP03 attack diagram shows the narrow drawing instead of the wide one"
    )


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


def test_table_of_contents_mutes_all_but_the_open_section_and_indents_subsections(open_tab):
    page = open_tab(TOC_PAGE, width=1280, height=800).page
    toc = page.get_by_role("navigation", name="Table of contents")
    subsection = next(entry for entry in toc.evaluate(TOC_ENTRIES) if entry["level"] == "H3")

    toc.get_by_role("link", name=subsection["name"], exact=True).click()
    page.mouse.move(0, 0)
    toc.evaluate(SETTLED)

    entries = toc.evaluate(TOC_ENTRIES)
    text = page.evaluate("getComputedStyle(document.body).color")
    bright = [entry["name"] for entry in entries if entry["color"] == text]
    assert len(bright) == 1, (
        f"after choosing {subsection['name']!r}, the table of contents on {TOC_PAGE} draws {len(bright)} of its "
        f"{len(entries)} entries in the text color, such as {bright[:3]}. Only the open section's entry should be"
    )
    sections = {entry["left"] for entry in entries if entry["level"] == "H2"}
    subsections = {entry["left"] for entry in entries if entry["level"] == "H3"}
    assert min(subsections) > max(sections), (
        f"the table of contents on {TOC_PAGE} starts subsections at x = {sorted(subsections)}, "
        f"not to the right of its sections at x = {sorted(sections)}"
    )

@pytest.mark.parametrize("width", MENU_WIDTHS)
def test_menu_opens_under_the_header_and_its_button_closes_it(open_tab, width):
    page = open_tab(START, width=width, height=844).page
    page.emulate_media(reduced_motion="reduce")
    button = page.get_by_role("button", name="Toggle Menu")
    closed_look = button.locator("svg").screenshot()

    open_menu(page)
    menu = page.get_by_role("dialog", name="Menu")
    # The page can scroll behind the open menu, which moves the header up past the specification bar.
    for scrolled in (0, 400):
        page.evaluate(f"window.scrollTo(0, {scrolled})")
        menu.evaluate(SETTLED)
        header = page.get_by_role("banner").bounding_box()
        top, bottom = menu.bounding_box()["y"], header["y"] + header["height"]
        assert bottom <= top <= bottom + 4, (
            f"at {width} px, scrolled {scrolled} px, the menu starts at y = {top:.0f}, not just under the header, "
            f"which ends at y = {bottom:.0f}"
        )
    box = button.bounding_box()
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    menu.wait_for(state="hidden", timeout=2000)
    page.mouse.move(0, 0)
    assert button.locator("svg").screenshot() == closed_look, f"at {width} px the closed menu's button still shows X"


@pytest.mark.parametrize("width", MENU_WIDTHS)
def test_menu_draws_every_page_link_alike(open_tab, width):
    page = open_tab(START, width=width, height=844).page

    links = open_menu(page).evaluate(MENU_LINKS)
    usual, count = Counter(tuple(look) for _, *look in links).most_common(1)[0]
    unlike = [name for name, *look in links if tuple(look) != usual]
    assert not unlike, f"at {width} px the menu draws these page links unlike its other {count} links: {unlike}"


@pytest.mark.parametrize("path", LONG_SIDEBAR_PAGES)
def test_nothing_covers_a_link_the_sidebar_shows_whole(open_tab, path):
    page = open_tab(path, width=1280, height=800).page
    sidebar = page.get_by_role("navigation", name="Navigation", exact=True)
    sidebar.evaluate(SETTLED)

    covered = sidebar.evaluate(COVERED_LINKS)
    assert not covered, (
        f"on {path} at 1280x800 the sidebar draws over {len(covered)} links it shows whole, which washes them out and "
        f"takes their clicks: {covered}"
    )


@pytest.mark.parametrize("path", SIDEBAR_PAGES)
def test_sidebar_marks_the_open_page_and_only_it(open_tab, path):
    page = open_tab(path, width=1280, height=800).page
    sidebar = page.get_by_role("navigation", name="Navigation", exact=True)

    links = sidebar.evaluate(SIDEBAR_FILLS)
    marked = sorted({sitefacts.page_of(link["href"]) for link in links if link["filled"]})
    assert marked == [path], f"on {path} the sidebar draws the fill of the open page behind its links to {marked}"


@pytest.mark.parametrize("width", [390, 1280])
@pytest.mark.parametrize("path", [sitefacts.page_path("start/index.md"), START])
def test_previous_and_next_links_line_up_with_the_page_column(open_tab, path, width):
    page = open_tab(path, width=width, height=800).page
    left, right = page.locator("main article").first.evaluate(COLUMN_EDGES)

    edges = {}
    previous = page.get_by_role("link", name=PREVIOUS_PAGE)
    if previous.count():
        edges["previous starts"] = (previous.evaluate(CONTENT_LEFT), left)
    following = page.get_by_role("link", name=NEXT_PAGE).bounding_box()
    edges["next ends"] = (following["x"] + following["width"], right)
    off = {name: f"at x = {got:.0f}, not {want:.0f}" for name, (got, want) in edges.items() if abs(got - want) > 1}
    assert not off, f"on {path} at {width} px the links under the page do not reach the page column's edges: {off}"


def test_specification_bar_keeps_to_one_line(open_tab):
    page = open_tab("/", width=SPEC_BAR_WIDTHS[0], height=800).page
    bar = page.get_by_role("complementary").filter(has=page.get_by_role("link", name="What's new"))

    wrapped = {}
    for width in SPEC_BAR_WIDTHS:
        page.set_viewport_size({"width": width, "height": 800})
        lines = bar.evaluate(TEXT_LINES)
        if len(lines) != 1:
            wrapped[width] = lines
    assert not wrapped, f"the specification bar runs to more than one line at these widths, by line tops: {wrapped}"


def test_home_page_opens_on_its_title(open_tab):
    article = open_tab("/", width=1280, height=800).page.locator("main article").first

    before = article.evaluate(BEFORE_TITLE)
    assert before == {"controls": [], "dates": []}, f"the home page shows these above its hero's title: {before}"


def test_page_labels_its_copy_button_and_shows_one_date(open_tab):
    article = open_tab(START, width=1280, height=800).page.locator("main article").first

    label = article.get_by_role("button", name="Copy page as Markdown").inner_text().strip()
    assert label == "Copy page as Markdown", f"at 1280 px the copy button on {START} reads {label!r}"
    dates = article.evaluate(BEFORE_TITLE)["dates"]
    assert len(dates) == 1, f"{START} shows {len(dates)} dates above its title: {dates}"
