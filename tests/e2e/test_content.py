"""What a reader sees of the guide's content components: code blocks, tables, headings, references in running text,
capabilities and statuses, incident and service cards, reader path cards, the risk grid, and the adoption journey."""

from __future__ import annotations

import io
from itertools import combinations

import pytest
from PIL import Image, ImageChops

import sitefacts

CODE_PAGE = "/tools/security-review-skill/"
MCP03 = sitefacts.risk_page("MCP03")
INCIDENTS = "/mcp/incidents/"
SERVICES = "/mcp/azure-services/"
RISK_ID = r"^MCP\d\d\b"

# For each code block whose code scrolls sideways under the block's copy button: the button's background and the
# block's.
COPY_BUTTONS = """() => [...document.querySelectorAll("article pre")]
  .filter((pre) => pre.scrollWidth > pre.clientWidth)
  .map((pre) => {
    const block = pre.parentElement;
    const button = [...block.querySelectorAll(":scope > button")].find((b) => b.textContent.trim() === "Copy");
    return [button ? getComputedStyle(button).backgroundColor : "no copy button", getComputedStyle(block).backgroundColor];
  })"""
HEADING_LOOK = """heading => ["color", "fontSize", "fontWeight", "lineHeight", "marginTop", "maxWidth"]
  .map((name) => getComputedStyle(heading)[name])"""
# For each header cell of the page's tables: its label, and the space above and below the label.
HEADER_GAPS = """() => [...document.querySelectorAll("article table thead th")].map((cell) => {
  const box = cell.getBoundingClientRect();
  const range = document.createRange();
  range.selectNodeContents(cell);
  const label = range.getBoundingClientRect();
  return [cell.textContent.trim(), Math.round(label.top - box.top), Math.round(box.bottom - label.bottom)];
})"""
# For each link in running text that a punctuation mark follows: its text, the space in px between its last letter
# and the mark, and whether the link draws a border or a background of its own.
LINKS_BEFORE_PUNCTUATION = """() => [...document.querySelectorAll("article .typography :is(p, li) a")]
  .filter((link) => link.nextSibling?.nodeType === Node.TEXT_NODE && /^[.,;:)]/.test(link.nextSibling.data))
  .filter((link) => !link.querySelector("code"))
  .map((link) => {
    const walker = document.createTreeWalker(link, NodeFilter.SHOW_TEXT, (node) =>
      node.data.trim() ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_SKIP);
    let text = null;
    while (walker.nextNode()) text = walker.currentNode;
    const end = text.data.trimEnd().length;
    const last = document.createRange();
    last.setStart(text, end - 1);
    last.setEnd(text, end);
    const mark = document.createRange();
    mark.setStart(link.nextSibling, 0);
    mark.setEnd(link.nextSibling, 1);
    const letter = [...last.getClientRects()].at(-1);
    const style = getComputedStyle(link);
    const boxed = parseFloat(style.borderTopWidth) > 0 || style.backgroundColor !== "rgba(0, 0, 0, 0)";
    return [link.textContent.trim(), Math.round((mark.getBoundingClientRect().left - letter.right) * 10) / 10, boxed];
  })"""
# The text of each inline code token in the matched elements that breaks across two or more lines.
SPLIT_TOKENS = """selector => [...document.querySelectorAll(selector)].filter((code) => {
  const range = document.createRange();
  range.selectNodeContents(code);
  return new Set([...range.getClientRects()].map((rect) => Math.round(rect.top))).size > 1;
}).map((code) => code.textContent)"""
# The space between the journey's steps and its left and right edges.
STEP_INSETS = """journey => {
  const box = journey.getBoundingClientRect();
  const steps = journey.querySelector("ol").getBoundingClientRect();
  return [Math.round(steps.left - box.left), Math.round(box.right - steps.right)];
}"""
# Each code block in an open collapsible block that hides part of its code behind a scroll bar.
CUT_CODE = """() => [...document.querySelectorAll("article details[open] pre")]
  .filter((pre) => pre.scrollHeight > pre.clientHeight + 1)
  .map((pre) => [pre.closest("details").querySelector("summary").textContent.trim(), pre.scrollHeight, pre.clientHeight])"""
# For each incident card: its title, the risk links that sit beside the date line, and each pair of Azure mitigations
# that share a line.
INCIDENT_LINES = """riskId => [...document.querySelectorAll("article article")].map((card) => {
  const meta = card.querySelector("time").closest("p").getBoundingClientRect();
  const risks = [...card.querySelectorAll("a")].filter((link) => new RegExp(riskId).test(link.textContent.trim()));
  const beside = risks.filter((link) => link.getBoundingClientRect().top < meta.bottom - 1).map((link) => link.textContent.trim());
  const controls = [...card.querySelectorAll(".g-cap")].map((cap) => [cap.textContent.trim().slice(0, 40), cap.getClientRects()]);
  const shared = [];
  for (let i = 1; i < controls.length; i++) {
    const before = [...controls[i - 1][1]].at(-1);
    const after = controls[i][1][0];
    if (after.top < before.bottom - 1) shared.push([controls[i - 1][0], controls[i][0]]);
  }
  return [card.querySelector("h3").textContent.trim(), beside, shared];
})"""
# For each incident card that lists Azure mitigations: its title, and the strip of its left padding beside the list, from
# the inside of its border to the left edge of its text, in page coordinates.
MITIGATION_GUTTERS = """() => [...document.querySelectorAll("article article")].flatMap((card) => {
  const label = [...card.querySelectorAll("p")].find((p) => p.textContent.trim() === "Azure mitigations:");
  if (!label) return [];
  const style = getComputedStyle(card);
  const list = label.nextElementSibling.getBoundingClientRect();
  const clip = {
    x: card.getBoundingClientRect().left + parseFloat(style.borderLeftWidth) + scrollX,
    y: list.top + scrollY,
    width: parseFloat(style.paddingLeft),
    height: list.height,
  };
  return [[card.querySelector("h3").textContent.replace("\u00b6", "").trim(), clip]];
})"""
# For each service whose card says where the guide covers it: the risk links and the page links that share a line.
COVERED_LINES = """riskId => [...document.querySelectorAll("article section")].map((service) => {
  const covered = [...service.querySelectorAll("p, div")].find((block) => block.textContent.trim().startsWith("Covered in"));
  if (!covered) return null;
  const links = [...covered.querySelectorAll("a")];
  const isRisk = (link) => new RegExp(riskId).test(link.textContent.trim());
  const lines = (link) => [...link.getClientRects()].map((rect) => [rect.top, rect.bottom]);
  const overlap = (a, b) => a.some(([top, bottom]) => b.some(([t, bt]) => top < bt - 1 && t < bottom - 1));
  const shared = [];
  for (const risk of links.filter(isRisk)) {
    for (const page of links.filter((link) => !isRisk(link))) {
      if (overlap(lines(risk), lines(page))) shared.push([risk.textContent.trim(), page.textContent.trim()]);
    }
  }
  return [service.querySelector("h3").textContent.trim(), shared];
}).filter((row) => row && row[1].length)"""
# The text of each status cell whose border also encloses its checked date.
DATES_INSIDE_A_BORDER = """() => [...document.querySelectorAll("article td")]
  .filter((cell) => cell.textContent.includes("checked"))
  .flatMap((cell) => [cell, ...cell.querySelectorAll("*")]
    .filter((element) => {
      const style = getComputedStyle(element);
      return parseFloat(style.borderTopWidth) > 0 && style.borderTopStyle !== "none" && element.textContent.includes("checked");
    })
    .map(() => cell.textContent.trim()))"""
# For each label of the page's first tab set: its text, its background, and whether it is the selected tab.
TAB_LABELS = """() => [...document.querySelector("article .tabbed-set").querySelectorAll(":scope > label")].map((label) => [
  label.textContent.trim(),
  getComputedStyle(label).backgroundColor,
  document.getElementById(label.htmlFor).checked,
])"""
# The risk grid's cards: for each, the top of its title link, and the top of its card.
RISK_TITLES = """() => [...document.querySelectorAll(".g-risk-card")].map((card) => [
  card.querySelector("a").textContent.trim(),
  Math.round(card.getBoundingClientRect().top),
  Math.round(card.querySelector("a").getBoundingClientRect().top),
])"""


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", [390, 1280])
def test_code_that_scrolls_under_the_copy_button_slides_behind_it(open_tab, width, scheme):
    tab = open_tab(CODE_PAGE, width=width, height=800, scheme=scheme)

    pairs = tab.page.evaluate(COPY_BUTTONS)
    assert pairs, f"no code block on {CODE_PAGE} scrolls sideways at {width} px"
    see_through = [button for button, block in pairs if button != block]
    assert not see_through, (
        f"at {width} px in the {scheme} scheme code shows through the copy buttons ({see_through}) "
        f"of blocks drawn in {pairs[0][1]}"
    )


@pytest.mark.parametrize("path", ["/adoption/deployment-architecture/", "/adoption/when-to-use-mcp/"])
def test_the_summary_heading_looks_like_the_other_section_headings(open_tab, path):
    page = open_tab(path).page

    # The baseline anchors keep these pages' #summary links working, so the heading keeps that id.
    summary = page.locator("article h2#summary").evaluate(HEADING_LOOK)
    others = [heading.evaluate(HEADING_LOOK) for heading in page.locator("article h2:not(#summary)").all()]
    usual = max(others, key=others.count)
    assert summary == usual, f"on {path} the Summary heading has {summary} where the other h2 headings have {usual}"


@pytest.mark.parametrize("path", ["/adoption/deployment-architecture/", CODE_PAGE, "/mcp/crosswalk/"])
def test_table_header_labels_sit_in_the_middle_of_the_header_row(open_tab, path):
    page = open_tab(path).page

    gaps = page.evaluate(HEADER_GAPS)
    assert gaps, f"{path} has no table with a header row"
    uneven = [(label, above, below) for label, above, below in gaps if abs(above - below) > 2]
    assert not uneven, f"on {path} these header labels sit off the middle of their cells (label, px above, px below): {uneven}"


@pytest.mark.parametrize("width", [390, 1280])
@pytest.mark.parametrize("path", ["/start/baseline/", "/whats-new/"])
def test_links_in_running_text_are_plain_and_keep_their_punctuation_close(open_tab, path, width):
    page = open_tab(path, width=width).page

    links = page.evaluate(LINKS_BEFORE_PUNCTUATION)
    assert links, f"no link in the running text of {path} has punctuation after it"
    apart = [(text, gap) for text, gap, _ in links if gap > 1]
    boxed = [text for text, _, box in links if box]
    assert not apart, f"on {path} at {width} px a gap in px opens before the punctuation after these links: {apart}"
    assert not boxed, f"on {path} at {width} px these links in running text draw a box: {boxed}"


def test_ids_in_a_tables_first_column_stay_on_one_line(open_tab):
    page = open_tab(CODE_PAGE).page

    split = page.evaluate(SPLIT_TOKENS, "article table:not([class]) td:first-child > code:only-child")
    assert not split, f"on {CODE_PAGE} at 1280 px these ids break across lines in the first column: {split}"


@pytest.mark.parametrize("path", ["/", "/adoption/", "/adoption/deployment-architecture/"])
def test_the_adoption_journey_spans_the_page_column(open_tab, path):
    page = open_tab(path).page
    journey = page.get_by_role("navigation", name="Adoption journey")

    width = journey.evaluate("journey => journey.getBoundingClientRect().width")
    column = page.locator("article .typography").evaluate("content => content.getBoundingClientRect().width")
    assert abs(width - column) <= 1, f"on {path} the adoption journey is {width:.0f} px wide in a {column:.0f} px column"
    if not journey.get_by_role("progressbar").count():
        left, right = journey.evaluate(STEP_INSETS)
        assert abs(left - right) <= 1, f"on {path} the journey's steps sit {left} px from its left edge and {right} px from its right"


def test_code_in_an_opened_collapsible_block_shows_whole(open_tab):
    path = "/adoption/build/testing/"
    page = open_tab(path).page

    summaries = page.locator("article details:has(pre) > summary")
    assert summaries.count(), f"{path} has no collapsible block with code"
    for summary in summaries.all():
        summary.click()
    cut = page.evaluate(CUT_CODE)
    assert not cut, f"on {path} code scrolls inside these opened blocks (block, code height, shown height): {cut}"


def test_each_reader_path_card_shows_its_own_picture(open_tab):
    page = open_tab("/").page

    pictures = []
    for path in sitefacts.data("journey")["reader_paths"]:
        card = page.locator("article li", has=page.get_by_role("link", name=path["label"], exact=True))
        box = card.bounding_box()
        # The picture tile sits in the card's top 4 rem, above the role's name.
        shot = page.screenshot(clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": 64})
        pictures.append((path["label"], Image.open(io.BytesIO(shot)).convert("L")))
    alike = []
    for (first, one), (second, other) in combinations(pictures, 2):
        width, height = min(one.width, other.width), min(one.height, other.height)
        changed = ImageChops.difference(one.crop((0, 0, width, height)), other.crop((0, 0, width, height)))
        if sum(changed.histogram()[65:]) < 40:
            alike.append((first, second))
    assert not alike, f"these reader path cards show the same picture: {alike}"


@pytest.mark.parametrize("width", [390, 1280])
def test_incident_cards_give_risks_and_mitigations_lines_of_their_own(open_tab, width):
    page = open_tab(INCIDENTS, width=width).page

    cards = page.evaluate(INCIDENT_LINES, RISK_ID)
    assert cards, f"{INCIDENTS} shows no incident card"
    beside = [(title, risks) for title, risks, _ in cards if risks]
    shared = [(title, pairs) for title, _, pairs in cards if pairs]
    assert not beside, f"at {width} px these cards run risks into their date line: {beside}"
    assert not shared, f"at {width} px these cards run Azure mitigations together on one line: {shared}"


@pytest.mark.parametrize("width", [390, 1280])
def test_incident_mitigation_bullets_sit_inside_the_cards_text(open_tab, width):
    page = open_tab(INCIDENTS, width=width).page

    gutters = page.evaluate(MITIGATION_GUTTERS)
    assert gutters, f"no incident card on {INCIDENTS} lists Azure mitigations"
    marked = []
    for title, clip in gutters:
        low, high = Image.open(io.BytesIO(page.screenshot(clip=clip, full_page=True))).convert("L").getextrema()
        if high - low > 32:
            marked.append(title)
    assert not marked, f"at {width} px these cards draw their mitigation bullets in the padding left of their text: {marked}"


@pytest.mark.parametrize("width", [390, 1280])
def test_service_cards_keep_risks_and_pages_on_separate_lines(open_tab, width):
    page = open_tab(SERVICES, width=width).page

    shared = page.evaluate(COVERED_LINES, RISK_ID)
    assert not shared, f"at {width} px these services run a risk and a guide page together on one line: {shared}"


@pytest.mark.parametrize("width", [768, 1280])
def test_a_status_cell_keeps_its_checked_date_outside_the_status_label(open_tab, width):
    page = open_tab(MCP03, width=width).page

    boxed = page.evaluate(DATES_INSIDE_A_BORDER)
    assert not boxed, f"on {MCP03} at {width} px these status cells draw their border around the checked date: {boxed}"


def test_risk_titles_line_up_across_each_row_of_the_grid(open_tab):
    page = open_tab("/").page

    rows: dict[int, list[tuple[str, int]]] = {}
    for title, card_top, title_top in page.evaluate(RISK_TITLES):
        rows.setdefault(card_top, []).append((title, title_top))
    ragged = [row for row in rows.values() if len({top for _, top in row}) > 1]
    assert not ragged, f"at 1280 px the risk titles in these rows start at different heights: {ragged}"


def test_on_a_phone_the_selected_role_tab_is_filled(open_tab):
    page = open_tab("/start/", width=390, height=844).page

    labels = page.evaluate(TAB_LABELS)
    selected = [background for _, background, checked in labels if checked]
    others = {background for _, background, checked in labels if not checked}
    assert len(selected) == 1 and selected[0] not in others, (
        f"at 390 px, where the role tabs take two rows, the selected tab has the same background as the others: {labels}"
    )


def test_code_shows_html_comment_markers_as_typed(open_tab):
    page = open_tab(MCP03).page

    joined = page.locator("article code").evaluate_all(
        "codes => codes.filter((code) => getComputedStyle(code).fontVariantLigatures !== 'none').map((code) => code.textContent)"
    )
    assert not joined, f"on {MCP03} these code elements let the font join characters such as <!-- into one sign: {joined[:5]}"
