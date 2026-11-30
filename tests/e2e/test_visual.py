"""Fonts and rendering differ between operating systems, so these tests run only inside the Playwright
container:
    python tests/e2e/container.py -m visual
    python tests/e2e/container.py -m visual --update-baselines
"""

from __future__ import annotations

import io
import os
from pathlib import Path

import pytest
from PIL import Image, ImageChops

BASELINES = Path(__file__).with_name("baselines")
PAGES = ["/", "/mcp/mcp03-tool-poisoning/", "/adoption/deployment-architecture/", "/mcp/", "/reference/components/"]
VIEWPORTS = {390: 844, 768: 1024, 1280: 800}
# Screens compared from the top of each page. Pages change below the fold with every content edit; the
# components page shows every component, so it gets more.
SCREENS = {"/reference/components/": 3}
PAGE_DATE_BLOCK = ".g-page-date"
MAX_DIFFERENT = 0.01
ANTIALIASING_NOISE_OUT_OF_255 = 24
# Lazy images below the fold load at an unpredictable time, so every image loads before the screenshot.
LOAD_IMAGES = """async () => {
  for (const image of document.images) image.loading = "eager";
  await Promise.all([...document.images].map((image) => image.decode().catch(() => {})));
  await document.fonts.ready;
}"""

pytestmark = [
    pytest.mark.visual,
    pytest.mark.skipif(
        not os.environ.get("GUIDE_E2E_CONTAINER"),
        reason="screenshots are compared only inside the Playwright container: python tests/e2e/container.py",
    ),
]


def different_pixels(expected: Image.Image, actual: Image.Image) -> tuple[float, Image.Image]:
    red, green, blue = ImageChops.difference(expected.convert("RGB"), actual.convert("RGB")).split()
    largest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    mask = largest.point(lambda value: 255 if value > ANTIALIASING_NOISE_OUT_OF_255 else 0)
    return mask.histogram()[255] / (mask.width * mask.height), mask


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", VIEWPORTS)
@pytest.mark.parametrize("path", PAGES)
def test_page_matches_its_baseline(open_blank_tab, base_url, results_dir, request, path, width, scheme):
    name = f"{path.strip('/').replace('/', '__') or 'index'}__{width}__{scheme}.png"
    height = SCREENS.get(path, 1) * VIEWPORTS[width]
    tab = open_blank_tab(width=width, height=VIEWPORTS[width], scheme=scheme)
    response = tab.page.goto(base_url + path.removeprefix("/"), wait_until="networkidle")
    assert response.status == 200, f"{path} answers {response.status}"
    tab.page.evaluate(LOAD_IMAGES)
    mask = [tab.page.locator(PAGE_DATE_BLOCK)]
    if height == VIEWPORTS[width]:
        png = tab.page.screenshot(animations="disabled", caret="hide", mask=mask)
    else:
        # A full-page capture resizes the viewport, which resizes the sticky sidebar and table of contents and changes
        # the heading that the table of contents marks, so taller captures mask both.
        clip = {"x": 0, "y": 0, "width": width, "height": height}
        mask.append(tab.page.get_by_role("navigation", name="Navigation", exact=True))
        mask.append(tab.page.get_by_role("navigation", name="Table of contents", exact=True))
        png = tab.page.screenshot(full_page=True, clip=clip, animations="disabled", caret="hide", mask=mask)

    baseline = BASELINES / name.replace(".png", ".webp")
    if request.config.getoption("update_baselines"):
        BASELINES.mkdir(exist_ok=True)
        Image.open(io.BytesIO(png)).save(baseline, lossless=True, method=6)
        return
    output = results_dir / "visual"
    output.mkdir(exist_ok=True)
    (output / name).write_bytes(png)
    assert baseline.is_file(), f"no baseline {name}. Write it with: python tests/e2e/container.py -m visual --update-baselines"
    expected, actual = Image.open(baseline), Image.open(io.BytesIO(png))
    if actual.size != expected.size:
        pytest.fail(f"{name}: the screenshot is {actual.size}, the baseline {expected.size}")
    share, diff = different_pixels(expected, actual)
    if share >= MAX_DIFFERENT:
        diff.save(output / name.replace(".png", ".diff.png"))
        pytest.fail(f"{name}: {share:.2%} of pixels differ from the baseline, over {MAX_DIFFERENT:.0%}")
