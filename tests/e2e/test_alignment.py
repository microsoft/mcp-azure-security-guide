from __future__ import annotations

import pytest

import sitefacts

# A risk page, an adoption page, the home page, and the component reference, which shows every block type.
PAGES = [
    sitefacts.risk_page("MCP01"),
    sitefacts.page_path("adoption/deployment-architecture.md"),
    "/",
    sitefacts.page_path("reference/components.md"),
]
# Each visible block placed directly in the content, and how far its left and right edges sit from the column's.
# The theme indents a list 1.5rem so its bullets and numbers draw inside the column, so a list's left edge is
# allowed to sit inside the column; its right edge must still meet the column's.
BLOCK_EDGES = """content => {
  const column = content.getBoundingClientRect();
  return [...content.children]
    .filter((block) => block.checkVisibility() && block.getBoundingClientRect().height > 0)
    .map((block) => {
      const box = block.getBoundingClientRect();
      const name = block.tagName.toLowerCase() + [...block.classList].map((c) => "." + c).join("");
      return {name, list: /^(ul|ol)$/i.test(block.tagName), left: box.left - column.left, right: box.right - column.right};
    });
}"""
# Each colored box in the content that draws an edge heavier on one side than the others: unequal border widths,
# a narrow background layer that runs the length of one edge, an inset shadow offset into a bar, or a narrow
# pseudo-element that runs the length of one edge. A box that scrolls sideways is left out: its edge shades are the
# scroll cue, which shows only while content sits past that edge.
ONE_SIDED_EDGES = r"""content => {
  const clear = (color) => color === "transparent" || /rgba?\(.*,\s*0\)$/.test(color);
  const page = getComputedStyle(document.body).backgroundColor;
  const bands = [];
  for (const box of [content, ...content.querySelectorAll("*")]) {
    if (!box.checkVisibility() || box.closest("svg")) continue;
    const style = getComputedStyle(box);
    if (/auto|scroll/.test(style.overflowX)) continue;
    const filled = (!clear(style.backgroundColor) && style.backgroundColor !== page) || style.backgroundImage !== "none";
    const sides = ["Top", "Right", "Bottom", "Left"].map((side) =>
      style[`border${side}Style`] === "none" || clear(style[`border${side}Color`]) ? 0 : parseFloat(style[`border${side}Width`]));
    if (!filled && sides.every((width) => width === 0)) continue;
    const name = box.tagName.toLowerCase() + [...box.classList].map((c) => "." + c).join("");
    const rect = box.getBoundingClientRect();
    if (new Set(sides).size > 1 && filled) bands.push(`${name} has borders of ${sides.join("/")} px`);
    const sizes = style.backgroundSize.split(",").map((size) => size.trim().split(/\s+/));
    for (const [width, height = "auto"] of sizes) {
      const across = (value, length) => value.endsWith("%") ? parseFloat(value) / 100 * length : parseFloat(value);
      const w = across(width, rect.width), h = across(height, rect.height);
      if ((w <= 6 && h >= 0.8 * rect.height) || (h <= 6 && w >= 0.8 * rect.width)) {
        bands.push(`${name} paints a ${width} by ${height} background band`);
      }
    }
    for (const shadow of style.boxShadow.split(/,(?![^(]*\))/)) {
      const lengths = shadow.includes("inset") ? (shadow.match(/-?[\d.]+px/g) || []).map(parseFloat) : [];
      if (lengths.length >= 2 && Math.max(Math.abs(lengths[0]), Math.abs(lengths[1])) >= 2 && !lengths[2]) {
        bands.push(`${name} draws an inset shadow bar: ${shadow.trim()}`);
      }
    }
    for (const pseudo of ["::before", "::after"]) {
      const mark = getComputedStyle(box, pseudo);
      if (mark.content === "none" || (clear(mark.backgroundColor) && mark.backgroundImage === "none")) continue;
      const w = parseFloat(mark.width), h = parseFloat(mark.height);
      if ((w <= 6 && h >= 0.8 * rect.height) || (h <= 6 && w >= 0.8 * rect.width)) {
        bands.push(`${name}${pseudo} is a ${w} by ${h} px bar along one edge`);
      }
    }
  }
  return bands;
}"""


@pytest.mark.parametrize("width", [1280, 1600, 1920])
@pytest.mark.parametrize("path", PAGES)
def test_every_block_shares_the_column_edges(open_tab, path, width):
    content = open_tab(path, width=width, height=900).page.locator("main article .typography")

    off = []
    for block in content.evaluate(BLOCK_EDGES):
        if abs(block["right"]) > 1 or (abs(block["left"]) > 1 and not (block["list"] and block["left"] > 0)):
            off.append(f"{block['name']} ({block['left']:+.0f} px left, {block['right']:+.0f} px right)")
    assert not off, f"on {path} at {width} px these blocks do not meet the column's edges: " + "; ".join(off)


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("path", PAGES)
def test_no_colored_box_draws_an_edge_band(open_tab, path, scheme):
    page = open_tab(path, width=1280, height=900, scheme=scheme).page
    page.evaluate("() => document.querySelectorAll('main article details').forEach((block) => { block.open = true; })")

    bands = page.locator("main article .typography").evaluate(ONE_SIDED_EDGES)
    assert not bands, f"on {path} in the {scheme} scheme: " + "; ".join(bands)
