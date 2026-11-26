"""Visual regression: five pages at three widths, in light and dark mode, match their committed baselines
in tests/e2e/baselines within 1 percent of pixels. Page dates are masked, because they change with every
commit. Each run saves its screenshots, and a diff mask for each failure, to test-results/e2e/visual.
Fonts and rendering differ between operating systems, so these tests run only inside the Playwright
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
MASKED = [".md-source-file"]
MAX_DIFFERENT = 0.01
# A pixel counts as different when a color channel moves by more than this, out of 255, so that
# anti-aliasing noise does not count.
CHANNEL_TOLERANCE = 24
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
    """The share of pixels that differ, and a mask that shows them in white."""
    red, green, blue = ImageChops.difference(expected.convert("RGB"), actual.convert("RGB")).split()
    largest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    mask = largest.point(lambda value: 255 if value > CHANNEL_TOLERANCE else 0)
    return mask.histogram()[255] / (mask.width * mask.height), mask


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("width", VIEWPORTS)
@pytest.mark.parametrize("path", PAGES)
def test_page_matches_its_baseline(open_tab, base_url, results_dir, request, path, width, scheme):
    name = f"{path.strip('/').replace('/', '__') or 'index'}__{width}__{scheme}.png"
    tab = open_tab(None, width=width, height=VIEWPORTS[width], scheme=scheme)
    response = tab.page.goto(base_url + path.removeprefix("/"), wait_until="networkidle")
    assert response.status == 200, f"{path} answers {response.status}"
    tab.page.evaluate(LOAD_IMAGES)
    mask = [tab.page.locator(selector) for selector in MASKED]
    png = tab.page.screenshot(full_page=True, animations="disabled", caret="hide", mask=mask)

    baseline = BASELINES / name
    if request.config.getoption("update_baselines"):
        BASELINES.mkdir(exist_ok=True)
        baseline.write_bytes(png)
        return
    # Every screenshot goes to test-results/e2e/visual, so a reviewer can see the pages a change renders.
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
