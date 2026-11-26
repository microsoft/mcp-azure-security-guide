"""Page weight: the bytes a first visit transfers stay within budget. The home page gets 1.5 MiB and each
risk page 1 MiB. The count covers every request until the network is idle, with an empty cache and
gzip as GitHub Pages serves it, and without scrolling, so lazy images below the fold do not count."""

from __future__ import annotations

import pytest
from playwright.sync_api import Request

import sitefacts

MIB = 2**20
BUDGETS = {"/": 1.5 * MIB} | {sitefacts.page_path(risk["page"]): 1 * MIB for risk in sitefacts.data("risks")["risks"]}


def transferred(request: Request) -> int:
    """Response headers plus the body as sent. Chromium reports a body size of 0 for a worker's script,
    so the body size comes from Content-Length, which the test server always sends."""
    sizes = request.sizes()
    response = request.response()
    length = response.headers.get("content-length") if response else None
    return sizes["responseHeadersSize"] + (int(length) if length else sizes["responseBodySize"])


@pytest.mark.parametrize("page", BUDGETS)
def test_first_visit_stays_within_budget(open_tab, base_url, page):
    tab = open_tab(None)
    finished: list[Request] = []
    tab.page.on("requestfinished", lambda request: finished.append(request))
    tab.page.goto(base_url + page.removeprefix("/"), wait_until="networkidle")

    weights = sorted(((transferred(request), request.url) for request in finished), reverse=True)
    total = sum(weight for weight, _ in weights)
    largest = "\n".join(f"  {weight / 1024:8.1f} KiB  {url}" for weight, url in weights[:10])
    assert total <= BUDGETS[page], (
        f"{page} transfers {total / MIB:.2f} MiB, over its {BUDGETS[page] / MIB:g} MiB budget. Largest:\n{largest}"
    )
