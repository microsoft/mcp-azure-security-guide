"""Accessibility: axe-core reports no serious or critical violation on any page, at phone and desktop
widths, in light and dark mode. The pages are the built sitemap plus the components page."""

from __future__ import annotations

from pathlib import Path

import pytest

AXE = Path(__file__).with_name("node_modules") / "axe-core" / "axe.min.js"
VIEWPORTS = {390: 844, 1280: 800}
BLOCKING_IMPACTS = ("critical", "serious")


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
