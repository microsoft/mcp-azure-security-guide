"""Fixtures for the browser tests: a built site served under its production base path, and Chromium tabs
that reach no other host unless a test stubs the request.

--site tests an existing build. Without it, the session builds the site into a temporary directory.
--update-baselines writes the visual baselines instead of comparing against them. Each run writes
visual diffs and summary.md, a Markdown table of results per test file, to test-results/e2e.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import threading
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, Page, Route, sync_playwright

import sitefacts
import siteserver

RESULTS = siteserver.REPO / "test-results" / "e2e"
SITE = pytest.StashKey[Path]()
OUTCOMES: dict[str, str] = {}

# A URL regular expression and the content type and body that answer it.
Stubs = dict[str, tuple[str, str]]


@dataclass
class Tab:
    page: Page
    outside: list[str]  # Every request to another host, blocked or stubbed, in order.


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--site", type=Path, help="built site to test (default: build one into a temporary directory)")
    parser.addoption("--update-baselines", action="store_true", help="write the visual baselines instead of comparing")


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "visual: screenshot comparison, run inside the Playwright container")


def built_site(config: pytest.Config) -> Path:
    """The --site directory, or a site built once per session. The build is not strict, so a warning
    that run_all.py reports does not stop the browser checks."""
    if SITE not in config.stash:
        site = config.getoption("site")
        if site is None:
            scratch = siteserver.REPO / ".scratch"
            scratch.mkdir(exist_ok=True)
            temp = Path(tempfile.mkdtemp(prefix="e2e-", dir=scratch))
            config.add_cleanup(lambda: shutil.rmtree(temp, ignore_errors=True))
            site = temp / "site"
            build = [sys.executable, "-m", "mkdocs", "build", "--quiet", "-d", str(site)]
            result = subprocess.run(build, cwd=siteserver.REPO, capture_output=True, text=True, encoding="utf-8")
            if result.returncode:
                raise pytest.UsageError(f"mkdocs build failed:\n{result.stderr}")
        elif not (site / "index.html").is_file():
            raise pytest.UsageError(f"--site {site} has no index.html")
        config.stash[SITE] = site.resolve()
    return config.stash[SITE]


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "sitemap_page" in metafunc.fixturenames:
        pages = sitefacts.sitemap_pages(built_site(metafunc.config))
        metafunc.parametrize("sitemap_page", pages, ids=pages)


@pytest.fixture(scope="session")
def base_url(request: pytest.FixtureRequest) -> Iterator[str]:
    server = siteserver.serve(built_site(request.config))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}{siteserver.BASE_PATH}"
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


def new_tab(
    browser: Browser,
    base_url: str,
    path: str | None = "/",
    *,
    width: int = 1280,
    height: int = 800,
    scheme: str = "light",
    stubs: Stubs | None = None,
    wait: str = "load",
) -> Tab:
    """Open a page of the site in a fresh browser context. Requests to other hosts are recorded and
    blocked, except those a stub answers. A path of None opens a blank tab. The caller closes
    tab.page.context. The verify-mcp-guide skill opens its tabs with this function too."""
    origin = base_url.removesuffix(siteserver.BASE_PATH)
    viewport = {"width": width, "height": height}
    context = browser.new_context(viewport=viewport, color_scheme=scheme, locale="en-US", timezone_id="UTC")
    context.set_default_timeout(10_000)
    outside: list[str] = []

    def handle(route: Route) -> None:
        url = route.request.url
        local = url.startswith(origin + "/")
        if not local:
            outside.append(url)
        stub = next((answer for pattern, answer in (stubs or {}).items() if re.search(pattern, url)), None)
        if stub:
            route.fulfill(content_type=stub[0], body=stub[1])
        elif local:
            route.continue_()
        else:
            route.abort()

    context.route("**/*", handle)
    tab = Tab(context.new_page(), outside)
    if path is not None:
        try:
            tab.page.goto(base_url + path.removeprefix("/"), wait_until=wait)
        except Exception:
            context.close()
            raise
    return tab


@pytest.fixture
def open_tab(browser: Browser, base_url: str) -> Iterator[Callable[..., Tab]]:
    """new_tab for one test. Its browser contexts close when the test ends."""
    tabs: list[Tab] = []

    def open_tab(path: str | None = "/", **options: Any) -> Tab:
        tabs.append(new_tab(browser, base_url, path, **options))
        return tabs[-1]

    yield open_tab
    for tab in tabs:
        tab.page.context.close()


@pytest.fixture(scope="session")
def results_dir() -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    return RESULTS


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if report.when == "call" or not report.passed:
        if OUTCOMES.get(report.nodeid) != "failed":
            OUTCOMES[report.nodeid] = "failed" if report.failed else report.outcome


def pytest_sessionfinish(session: pytest.Session) -> None:
    if not OUTCOMES:
        return
    counts: dict[str, Counter[str]] = defaultdict(Counter)
    for nodeid, outcome in OUTCOMES.items():
        counts[nodeid.split("::")[0].rsplit("/", 1)[-1]][outcome] += 1
    rows = [f"| {name} | {c['passed']} | {c['failed']} | {c['skipped']} |" for name, c in sorted(counts.items())]
    table = ["### Browser checks", "", "| Tests | Passed | Failed | Skipped |", "|---|---|---|---|", *rows]
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "summary.md").write_text("\n".join(table) + "\n", encoding="utf-8")
