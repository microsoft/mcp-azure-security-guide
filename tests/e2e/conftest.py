from __future__ import annotations

import re
import shutil
import tempfile
import threading
from collections import Counter, defaultdict
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NamedTuple

import pytest
from playwright.sync_api import Browser, Page, Playwright, Route, sync_playwright

import sitefacts
import siteserver

RESULTS = siteserver.REPO / "test-results" / "e2e"
SITE = pytest.StashKey[Path]()
OUTCOMES: dict[str, str] = {}


class Stub(NamedTuple):
    content_type: str
    body: str


@dataclass
class Tab:
    page: Page
    off_origin_urls: list[str]


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption("--site", type=Path, help="built site to test (default: build one into a temporary directory)")
    parser.addoption("--update-baselines", action="store_true", help="write the visual baselines instead of comparing")


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "visual: screenshot comparison, run inside the Playwright container")


def built_site(config: pytest.Config) -> Path:
    if SITE not in config.stash:
        site = config.getoption("site")
        if site is None:
            scratch = siteserver.REPO / ".scratch"
            scratch.mkdir(exist_ok=True)
            temp = Path(tempfile.mkdtemp(prefix="e2e-", dir=scratch))
            config.add_cleanup(lambda: shutil.rmtree(temp, ignore_errors=True))
            site = temp / "site"
            result = siteserver.build_site_leaving_warnings_to_run_all(
                site, capture_output=True, text=True, encoding="utf-8"
            )
            if result.returncode:
                raise pytest.UsageError(f"properdocs build failed:\n{result.stderr}")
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
def playwright() -> Iterator[Playwright]:
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def browser(playwright: Playwright) -> Iterator[Browser]:
    browser = playwright.chromium.launch()
    yield browser
    browser.close()


def new_blank_tab(
    browser: Browser,
    base_url: str,
    *,
    width: int = 1280,
    height: int = 800,
    scheme: str = "light",
    is_mobile: bool = False,
    stubs: dict[str, Stub] | None = None,
    **context_options: Any,
) -> Tab:
    origin = base_url.removesuffix(siteserver.BASE_PATH)
    viewport = {"width": width, "height": height}
    context = browser.new_context(
        viewport=viewport, color_scheme=scheme, is_mobile=is_mobile, locale="en-US", timezone_id="UTC", **context_options
    )
    context.set_default_timeout(10_000)
    off_origin_urls: list[str] = []

    def handle(route: Route) -> None:
        url = route.request.url
        local = url.startswith(origin + "/")
        if not local:
            off_origin_urls.append(url)
        stub = next((answer for pattern, answer in (stubs or {}).items() if re.search(pattern, url)), None)
        if stub:
            route.fulfill(content_type=stub.content_type, body=stub.body)
        elif local:
            route.continue_()
        else:
            route.abort()

    context.route("**/*", handle)
    return Tab(context.new_page(), off_origin_urls)


def new_tab(browser: Browser, base_url: str, path: str = "/", *, wait: str = "load", **options: Any) -> Tab:
    """The caller closes tab.page.context. The verify-mcp-guide skill opens its tabs with this function too."""
    tab = new_blank_tab(browser, base_url, **options)
    try:
        tab.page.goto(base_url + path.removeprefix("/"), wait_until=wait)
    except Exception:
        tab.page.context.close()
        raise
    return tab


@pytest.fixture
def open_blank_tab(browser: Browser, base_url: str) -> Iterator[Callable[..., Tab]]:
    tabs: list[Tab] = []

    def open_blank_tab(**options: Any) -> Tab:
        tabs.append(new_blank_tab(browser, base_url, **options))
        return tabs[-1]

    yield open_blank_tab
    for tab in tabs:
        tab.page.context.close()


@pytest.fixture
def open_tab(browser: Browser, base_url: str) -> Iterator[Callable[..., Tab]]:
    tabs: list[Tab] = []

    def open_tab(path: str = "/", **options: Any) -> Tab:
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
