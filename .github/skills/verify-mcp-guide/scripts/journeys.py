"""Feature journeys for verify.py: each drives one feature of the guide in Chromium the way a reader does,
checks what the reader would see against the repository's data files, and records every step.

The feature map in ../features/ describes each journey step by step. Expected values come from
tests/e2e/sitefacts.py and docs/data, so the journeys follow the content as it changes.
"""

from __future__ import annotations

import json
import re
import time
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from playwright.sync_api import Browser, Locator, Page
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

import sitefacts
import siteserver
from conftest import Tab, new_tab
from test_consent import GOOGLE, STUBS
from test_layout import click_failure_reason, open_menu
from test_print import CHROME
from test_search import open_search

T = TypeVar("T")
PHONE = {"width": 390, "height": 844}
# Wide diagrams switch to narrow below 52.5rem (840 px) for 900 to 1299 unit SVGs, 46.3rem for 830 to 879 unit SVGs, and 43.75rem (700 px) for narrower ones. At 1440 px the content box is the 760 px page column, so every diagram up to 879 units shows wide.
WIDE = {"width": 1440, "height": 900}


class StepFailed(Exception):
    """A step saw something other than what it expected. The journey stops there."""


class Journey:
    """One drive of one feature. Every step leaves a viewport screenshot, an ARIA snapshot, and a row in
    journey.md in the journey's evidence folder."""

    def __init__(self, browser: Browser, base_url: str, folder: Path) -> None:
        self.browser = browser
        self.base_url = base_url
        self.folder = folder
        self.rows: list[str] = []
        self.tabs: list[Tab] = []

    def open(self, path: str = "/", **options: Any) -> Tab:
        """A page in a fresh browser context that blocks other hosts unless a stub answers (conftest.new_tab)."""
        self.tabs.append(new_tab(self.browser, self.base_url, path, **options))
        return self.tabs[-1]

    def url(self, path: str) -> str:
        return self.base_url + path.removeprefix("/")

    def step(self, name: str, page: Page, *, want: str, saw: str, ok: bool, region: Locator | None = None) -> None:
        number = len(self.rows) + 1
        stem = f"{number:02d}-{slug(name)}"
        target = page.locator(":root")
        if region is not None and region.is_visible():
            region.scroll_into_view_if_needed()
            target = region
        page.screenshot(path=self.folder / f"{stem}.png")
        (self.folder / f"{stem}.aria.yml").write_text(target.aria_snapshot(), encoding="utf-8")
        result = "PASS" if ok else "FAIL"
        self.rows.append(f"| {number} | {name} | {cell(want)} | {cell(saw)} | {result} | [{stem}.png]({stem}.png) |")
        print(f"{result}  {name}: {saw}", flush=True)
        if not ok:
            raise StepFailed(f"{name}: expected {want}; saw {saw}")

    def record_error(self, error: Exception) -> str:
        """A row and a screenshot for a step that could not run, such as a handle that never appeared."""
        first = str(error).splitlines()[0] if str(error) else ""
        reason = " ".join(f"{type(error).__name__}: {first}".split())
        number = len(self.rows) + 1
        shot = ""
        if self.tabs and not self.tabs[-1].page.is_closed():
            shot = f"{number:02d}-error.png"
            self.tabs[-1].page.screenshot(path=self.folder / shot)
        self.rows.append(f"| {number} | (step could not run) | | {cell(reason)} | FAIL | {shot} |")
        print(f"FAIL  {reason}", flush=True)
        return reason

    def write(self, feature: str, context: str, failure: str) -> None:
        off_origin_urls = sorted({url for tab in self.tabs for url in tab.off_origin_urls})
        lines = [
            f"# {feature} journey",
            "",
            f"{context}. Driven {time.strftime('%Y-%m-%d %H:%M:%S')}.",
            "",
            "| # | Step | Expected | Observed | Result | Screenshot |",
            "|---|---|---|---|---|---|",
            *self.rows,
            "",
            f"Result: FAIL. {failure}" if failure else f"Result: PASS, {len(self.rows)} steps.",
            "",
            f"Requests to other hosts, blocked or stubbed: {len(off_origin_urls)}",
            *(f"- {url}" for url in off_origin_urls),
        ]
        (self.folder / "journey.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def close(self) -> None:
        for tab in self.tabs:
            tab.page.context.close()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "home"


def cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def words(locator: Locator) -> str:
    """The element's text on one line, as the data files spell it: without CSS text-transform or heading permalinks."""
    return " ".join((locator.text_content() or "").replace("\u00b6", "").split())


def shown(locator: Locator) -> str:
    return "shown" if locator.is_visible() else "hidden"


def settled(read: Callable[[], T], ready: Callable[[T], bool] = lambda value: True, timeout: float = 8) -> T:
    """read() once it is ready and returns the same value twice in a row, 0.3 seconds apart."""
    deadline = time.monotonic() + timeout
    value = read()
    while time.monotonic() < deadline:
        time.sleep(0.3)
        value, previous = read(), value
        if value == previous and ready(value):
            break
    return value


def on(path: str) -> Callable[[str], bool]:
    """A URL predicate for wait_for_url: the URL is the page at this path, whatever its query or fragment."""
    return lambda url: sitefacts.page_of(url) == path


def risk(risk_id: str) -> dict:
    return next(entry for entry in sitefacts.data("risks")["risks"] if entry["id"] == risk_id)


def covering_risks(service_id: str) -> list[str]:
    """Risks whose entry in risks.yml lists the service, or whose page cites the service or one of its capabilities."""
    capabilities = [cap["id"] for cap in sitefacts.data("azure_services")["capabilities"] if cap["service"] == service_id]
    tokens = [f"svc:{service_id}"] + [f"{kind}:{cap}" for cap in capabilities for kind in ("cap", "status", "capnote")]
    cited = re.compile(r"\[\[(?:" + "|".join(map(re.escape, tokens)) + r")\]\]")
    return sorted(
        entry["id"]
        for entry in sitefacts.data("risks")["risks"]
        if service_id in entry["services"] or cited.search((sitefacts.DOCS / entry["page"]).read_text(encoding="utf-8"))
    )


def search_for(page: Page, box: Locator, query: str) -> tuple[str, list[str]]:
    """Clear the box, type the query key by key, and return the search's answer: the message it shows when nothing
    matches, and the result pages. The last answer stays on screen until a new one replaces it, so this waits for
    the new answer before reading it."""
    results = page.locator(sitefacts.SEARCH_RESULTS)
    previous = results.evaluate_handle("results => results.firstElementChild")
    box.fill("")
    box.press_sequentially(query)
    page.wait_for_function(
        "([results, previous]) => results.firstElementChild && results.firstElementChild !== previous",
        arg=[results.element_handle(), previous],
    )

    def read() -> tuple[str, list[str]]:
        links = results.get_by_role("link").evaluate_all("links => links.map(link => link.href)")
        return ("" if links else words(results)), [sitefacts.page_of(link) for link in links]

    return settled(read)


def search(journey: Journey) -> None:
    # Search drops a query that arrives before its index has loaded, so the page settles before the first query.
    page = journey.open("/", wait="networkidle").page
    dialog = page.get_by_role("dialog", name="Search")
    box = page.get_by_role("searchbox", name="Search documentation")
    page.keyboard.press("ControlOrMeta+k")
    focused = box.is_visible() and box.evaluate("box => box === document.activeElement")
    journey.step(
        "Keyboard entry", page, want="pressing Ctrl+K opens search with focus in the search box",
        saw=f"search box {shown(box)}, {'focused' if focused else 'not focused'}", ok=focused, region=dialog,
    )

    services = dict(sitefacts.service_queries())
    queries = [
        ("Risk id", "MCP03", {sitefacts.risk_page("MCP03")}),
        ("Risk title", risk("MCP03")["title"], {sitefacts.risk_page("MCP03")}),
        ("Azure service", "Azure Key Vault", services["Azure Key Vault"]),
    ]
    for name, query, expected in queries:
        _, pages = search_for(page, box, query)
        first = pages[0] if pages else "no result"
        journey.step(
            name, page, want=f"typing {query!r} lists one of {sorted(expected)} first",
            saw=f"{len(pages)} results; first {first}", ok=first in expected, region=dialog,
        )

    message, pages = search_for(page, box, "zzqxv")
    journey.step(
        "No match", page, want=f"typing 'zzqxv' shows {sitefacts.NO_SEARCH_RESULTS!r} and no result",
        saw=f"{message!r}; {len(pages)} results", ok=message == sitefacts.NO_SEARCH_RESULTS and not pages, region=dialog,
    )

    target = sitefacts.risk_page("MCP07")
    search_for(page, box, "MCP07")
    dialog.get_by_role("link").first.click()
    page.wait_for_url(on(target))
    heading = words(page.locator("h1").first)
    journey.step(
        "Open a result", page, want=f"choosing the first result for 'MCP07' opens {target}",
        saw=f"{sitefacts.page_of(page.url)} with heading {heading!r}", ok=heading.startswith("MCP07"),
    )

    phone = journey.open("/", **PHONE).page
    box = open_search(phone)
    focused = box.evaluate("box => box === document.activeElement")
    journey.step(
        "Phone entry", phone, want="the header search button on a 390 px phone opens the search box with focus",
        saw=f"search box {shown(box)}, {'focused' if focused else 'not focused'}", ok=box.is_visible() and focused,
    )

    expected = sitefacts.risk_page("MCP05")
    shared = journey.open("/?q=MCP05", wait="networkidle").page
    dialog = shared.get_by_role("dialog", name="Search")
    box = shared.get_by_role("searchbox", name="Search documentation")
    links = dialog.get_by_role("link")
    hrefs = settled(lambda: links.evaluate_all("links => links.map(link => link.href)"), ready=bool, timeout=4)
    value = box.input_value() if box.is_visible() else ""
    first = sitefacts.page_of(hrefs[0]) if hrefs else "no result"
    journey.step(
        "Shared search link", shared, want=f"/?q=MCP05 opens search with MCP05 in the box and lists {expected} first",
        saw=f"search {shown(dialog)}, box {value!r}; first {first}", ok=value == "MCP05" and first == expected,
        region=dialog,
    )


def nav_section(doc: str) -> str:
    """Label of the top-level nav section that lists a docs page directly."""
    return next(label for entry in sitefacts.config()["nav"] for label, pages in entry.items() if doc in pages)


def risk_page(journey: Journey) -> None:
    entry = risk("MCP03")
    path = sitefacts.risk_page("MCP03")
    services = {service["id"]: service for service in sitefacts.data("azure_services")["services"]}
    coverage = {level["id"]: level["label"] for level in sitefacts.data("risks")["coverage_levels"]}
    page = journey.open(path, **WIDE).page

    banner = page.locator("header.g-banner--risk")
    badge = banner.locator(".g-badge")
    want = {
        "eyebrow": nav_section(entry["page"]),
        "title": f"{entry['id']}: {entry['title']}",
        "summary": " ".join(entry["summary"].split()),
        "badge": f"{coverage[entry['coverage']]} #{entry['legacy_coverage_slug']}",
        "services": [services[service]["short"] for service in entry["services"]],
    }
    saw = {
        "eyebrow": words(banner.locator(".g-banner__eyebrow")),
        "title": words(banner.locator("h1")),
        "summary": words(banner.locator(".g-banner__summary")),
        "badge": f"{words(badge)} #{badge.get_attribute('id')}",
        "services": [words(chip) for chip in banner.locator(".g-chip--service").all()],
    }
    differ = [key for key in want if want[key] != saw[key]]
    journey.step(
        "Banner", page, want="eyebrow, title, summary, coverage badge with its old anchor, and service chips from risks.yml",
        saw="all match" if not differ else "; ".join(f"{key} {saw[key]!r}, expected {want[key]!r}" for key in differ),
        ok=not differ, region=banner,
    )

    manifest = json.loads((sitefacts.DOCS / "diagrams" / "manifest.json").read_text(encoding="utf-8"))["mcp03-attack"]
    figure = page.locator("figure#diagram-mcp03-attack")
    figure.scroll_into_view_if_needed()
    wide, narrow = figure.locator(".g-diagram__art--wide"), figure.locator(".g-diagram__art--narrow")
    caption = words(figure.locator("figcaption"))
    journey.step(
        "Diagram", page, want=f"caption {manifest['title']!r} and the wide drawing, not the narrow one, at 1440 px",
        saw=f"caption {caption!r}; wide {shown(wide)}, narrow {shown(narrow)}",
        ok=caption == manifest["title"] and wide.is_visible() and not narrow.is_visible(), region=figure,
    )

    figure.locator("summary", has_text="Text description").click()
    details = figure.locator("details.g-diagram__desc")
    description = words(details.locator("p"))
    is_open = details.evaluate("details => details.open")
    journey.step(
        "Text description", page, want="the disclosure opens and shows the manifest.json description",
        saw=f"{'open' if is_open else 'closed'}; {description[:80]!r}",
        ok=is_open and description == " ".join(manifest["description"].split()), region=figure,
    )

    with page.expect_response(lambda response: response.url.endswith("/diagrams/mcp03-attack.svg")) as answer:
        figure.get_by_role("link", name="Open full-size diagram").click()
    response = answer.value
    kind = response.headers.get("content-type", "")
    journey.step(
        "Full-size diagram", page, want="the link opens diagrams/mcp03-attack.svg as an SVG image",
        saw=f"{sitefacts.page_of(page.url)} answered {response.status} {kind}",
        ok=response.status == 200 and kind.startswith("image/svg+xml"),
    )
    page.go_back()

    phone = journey.open(path, **PHONE).page
    figure = phone.locator("figure#diagram-mcp03-attack")
    figure.scroll_into_view_if_needed()
    wide, narrow = figure.locator(".g-diagram__art--wide"), figure.locator(".g-diagram__art--narrow")
    journey.step(
        "Diagram on a phone", phone, want="the narrow drawing replaces the wide one at 390 px",
        saw=f"wide {shown(wide)}, narrow {shown(narrow)}", ok=narrow.is_visible() and not wide.is_visible(),
        region=figure,
    )

    capabilities = sitefacts.data("azure_services")["capabilities"]
    cap = page.locator(".g-cap", has=page.locator(".g-hovercard__note")).first
    name, source = words(cap.locator(".g-cap__name")), cap.locator(".g-cap__name").get_attribute("href")
    capability = next(item for item in capabilities if item["name"] == name and item["source"] == source)
    trigger = cap.locator(".g-badge__label")
    card = page.locator(f"[id='{trigger.get_attribute('popovertarget')}']")
    trigger.scroll_into_view_if_needed()
    trigger.hover()
    card.wait_for(state="visible")
    want = f"Checked {capability['checked']} · Source page {' '.join(capability['note'].split())}"
    is_open = card.evaluate("card => card.matches(':popover-open')")
    journey.step(
        "Status card", page,
        want=f"hovering the {words(trigger)!r} badge of {name!r} opens a card with its checked date, source, and note",
        saw=f"{'open' if is_open else 'closed'}; {words(card)[:100]!r}",
        ok=is_open and words(card) == want and card.locator("a").get_attribute("href") == capability["source"],
        region=cap,
    )
    page.keyboard.press("Escape")
    is_open = card.evaluate("card => card.matches(':popover-open')")
    journey.step(
        "Close the card", page, want="Escape closes the card", saw="open" if is_open else "closed", ok=not is_open,
    )

    related = page.get_by_role("navigation", name="Related pages")
    pages = sitefacts.nav_pages()
    here = pages.index(path)
    pager = set(pages[max(0, here - 1) : here] + pages[here + 1 : here + 2])
    want = [risk_id for risk_id in entry["related"] if sitefacts.risk_page(risk_id) not in pager]
    chips = related.locator(".g-next__risks .g-chip__id").all_inner_texts()
    journey.step(
        "Related risks", page,
        want=f"risk chips {want}: the related list in risks.yml without the pages the pager links ({sorted(pager)})",
        saw=str(chips), ok=chips == want, region=related,
    )
    related.locator(".g-next__risks a").first.click()
    page.wait_for_url(on(sitefacts.risk_page(want[0])))
    heading = words(page.locator("h1").first)
    journey.step(
        "Open a related risk", page, want=f"the first chip opens {want[0]}",
        saw=f"{sitefacts.page_of(page.url)} with heading {heading!r}", ok=heading.startswith(want[0]),
    )

    following = next(item for item in sitefacts.data("risks")["risks"] if sitefacts.risk_page(item["id"]) == pages[here + 1])
    page = journey.open(path, **WIDE).page
    name = f"Next: {following['id']}: {following['title']}"
    card = page.get_by_role("link", name=name, exact=True)
    reason = card.evaluate("link => document.getElementById(link.getAttribute('aria-describedby'))?.textContent.trim()")
    summary = " ".join(following["summary"].split())
    journey.step(
        "Next page", page, want=f"one card named {name!r}, described by its summary in risks.yml",
        saw=f"{card.count()} card; description {reason!r}", ok=card.count() == 1 and reason == summary,
        region=page.locator("#bottom-navigation"),
    )
    card.click()
    page.wait_for_url(on(pages[here + 1]))
    heading = words(page.locator("h1").first)
    journey.step(
        "Open the next page", page, want=f"the card opens {following['id']}",
        saw=f"{sitefacts.page_of(page.url)} with heading {heading!r}", ok=heading.startswith(following["id"]),
    )


def azure_services(journey: Journey) -> None:
    catalog = sitefacts.data("azure_services")
    path = sitefacts.page_path("mcp/azure-services.md")
    page = journey.open("/mcp/").page
    menu = page.get_by_role("navigation", name="Navigation")
    menu.get_by_role("link", name="Azure services", exact=True).click()
    page.wait_for_url(on(path))
    heading = words(page.locator("h1").first)
    journey.step(
        "Reach from the menu", page, want=f"the Azure services link in the menu opens {path}",
        saw=f"{sitefacts.page_of(page.url)} with heading {heading!r}", ok=heading == "Azure services",
    )

    ids = page.locator("section.g-service h3").evaluate_all("headings => headings.map(heading => heading.id)")
    expected = [service["id"] for service in catalog["services"]]
    missing, extra = sorted(set(expected) - set(ids)), sorted(set(ids) - set(expected))
    journey.step(
        "Catalog", page, want=f"one section for each of the {len(expected)} services in azure_services.yml",
        saw=f"{len(ids)} sections; missing {missing}; extra {extra}", ok=sorted(ids) == sorted(expected),
    )

    service = next(entry for entry in catalog["services"] if entry["id"] == "key-vault")
    page = journey.open(f"{path}#key-vault").page
    heading = page.locator("h3#key-vault")
    height = page.viewport_size["height"]
    # The theme scrolls smoothly, so the heading's place is read once the scroll stops.
    top = settled(
        lambda: heading.evaluate("heading => heading.getBoundingClientRect().top"), ready=lambda y: 0 <= y < height
    )
    in_view = 0 <= top < height
    journey.step(
        "Deep link", page, want="#key-vault scrolls the Azure Key Vault heading into view",
        saw=f"heading {words(heading)!r} at {top:.0f} px", ok=words(heading) == service["name"] and in_view,
    )

    section = page.locator("section.g-service", has=heading)
    docs = section.get_by_role("link", name="Microsoft documentation").get_attribute("href")
    covered = section.locator(".g-service__pages .g-chip__id").all_inner_texts()
    capabilities = section.locator(".g-service__capabilities li").all()
    shown_caps = [
        (words(item.locator(".g-cap__name")), words(item.locator(".g-badge__label"))) for item in capabilities
    ]
    statuses = {status["id"]: status["label"] for status in catalog["statuses"]}
    want_caps = [(cap["name"], statuses[cap["status"]]) for cap in catalog["capabilities"] if cap["service"] == "key-vault"]
    want_risks = covering_risks("key-vault")
    ok = docs == service["url"] and sorted(covered) == want_risks and shown_caps == want_caps
    journey.step(
        "Service details", page, want=f"product link {service['url']}, risks {want_risks}, capabilities {want_caps}",
        saw=f"product link {docs}, risks {sorted(covered)}, capabilities {shown_caps}", ok=ok, region=section,
    )

    section.locator(".g-service__pages a.g-chip").first.click()
    page.wait_for_url(on(sitefacts.risk_page(covered[0])))
    heading = words(page.locator("h1").first)
    journey.step(
        "Open a covering risk", page, want=f"the {covered[0]} chip opens its risk page",
        saw=f"{sitefacts.page_of(page.url)} with heading {heading!r}", ok=heading.startswith(covered[0]),
    )


def navigation(journey: Journey) -> None:
    page = journey.open("/").page
    banner = page.get_by_role("banner")
    tabs = page.get_by_role("navigation", name="Tabs")
    labels = [" ".join(label.split()) for label in tabs.get_by_role("link").all_inner_texts()]
    expected = sitefacts.nav_sections()
    title = banner.get_by_role("link", name=sitefacts.config()["site_name"], exact=True)
    home = sitefacts.page_of(title.evaluate("link => link.href")) if title.is_visible() else "nothing"
    journey.step(
        "Header tabs", page, want=f"one tab per nav section at 1280 px, {expected}, and the site title linking /",
        saw=f"tabs {labels}; the site title links {home}", ok=labels == expected and home == "/", region=banner,
    )

    target = sitefacts.page_path("adoption/build/testing.md")
    phone = journey.open(sitefacts.risk_page("MCP03"), **PHONE).page
    menu = open_menu(phone)
    hrefs = menu.locator("a[href]").evaluate_all("links => links.map(link => link.href)")
    index = next(i for i, href in enumerate(hrefs) if sitefacts.page_of(href) == target and "#" not in href)
    menu.locator("a[href]").nth(index).click()
    phone.wait_for_url(on(target))
    journey.step(
        "Two taps on a phone", phone, want=f"menu button, then one link, opens {target} from a risk page at 390 px",
        saw=sitefacts.page_of(phone.url), ok=sitefacts.page_of(phone.url) == target,
    )

    old, new = "mcp/mcp03.md", sitefacts.redirects()["mcp/mcp03.md"]
    moved = journey.open(sitefacts.page_path(old)).page
    moved.wait_for_url(on(sitefacts.page_path(new)))
    journey.step(
        "Old URL", moved, want=f"{sitefacts.page_path(old)} redirects to {sitefacts.page_path(new)}",
        saw=sitefacts.page_of(moved.url), ok=sitefacts.page_of(moved.url) == sitefacts.page_path(new),
    )

    anchors = sitefacts.data("moved_anchors")
    old, new = next((key, value) for key, value in anchors.items() if key.startswith("index.md#") and "#" in value)
    doc, anchor = new.split("#")
    expected = f"{sitefacts.page_path(doc)}#{anchor}"
    landing = journey.open("/#" + old.split("#")[1]).page
    landing.wait_for_url(lambda url: url.endswith(expected.removeprefix("/")))
    arrived = landing.url.removeprefix(journey.base_url.rstrip("/"))
    journey.step(
        "Moved anchor", landing, want=f"/#{old.split('#')[1]} follows moved_anchors.yml to {expected}",
        saw=arrived, ok=arrived == expected,
    )

    page = journey.open("/").page
    bar = page.locator(".g-specbar")
    spec = sitefacts.config()["extra"]["guide_site"]["spec_version"]
    journey.step(
        "Specification bar", page, want=f"the bar names MCP specification {spec}", saw=words(bar),
        ok=f"Aligned with MCP specification {spec}" in words(bar), region=bar,
    )
    dismiss = page.get_by_role("button", name="Don't show this again")
    try:
        dismiss.click(timeout=3000)
        clicked = "clicked the X"
    except PlaywrightTimeoutError as error:
        clicked = f"the X cannot be clicked: {click_failure_reason(error)}"
    page.goto(journey.url("/mcp/"))
    journey.step(
        "Dismiss the bar", page, want="clicking the X hides the bar, and it stays hidden on the next page",
        saw=f"{clicked}; bar {shown(page.locator('.g-specbar'))} on /mcp/", ok=not page.locator(".g-specbar").is_visible(),
    )

    page = journey.open("/").page
    tabs = page.get_by_role("navigation", name="Tabs")
    tabs.get_by_role("link", name="OWASP MCP Top 10").click()
    page.wait_for_url(on("/mcp/"))
    active = [words(tab) for tab in tabs.locator(sitefacts.ACTIVE_TAB).all()]
    journey.step(
        "Open a tab", page, want="the OWASP MCP Top 10 tab opens /mcp/ and stays marked active",
        saw=f"{sitefacts.page_of(page.url)}; tabs marked active {active}", ok=active == ["OWASP MCP Top 10"], region=tabs,
    )


def consent_and_feedback(journey: Journey) -> None:
    path = sitefacts.risk_page("MCP03")

    def google(tab: Tab) -> list[str]:
        return [url for url in tab.off_origin_urls if GOOGLE.match(url)]

    tab = journey.open(path, wait="networkidle")
    page = tab.page
    form, cookies = page.locator("form.g-feedback"), page.get_by_role("button", name="Manage cookies")
    journey.step(
        "Consent library blocked", page, want="no feedback form, no Manage cookies button, and no request to Google",
        saw=f"feedback {shown(form)}, Manage cookies {shown(cookies)}, {len(google(tab))} Google requests",
        ok=not form.is_visible() and not cookies.is_visible() and not google(tab),
    )

    tab = journey.open(path, stubs=STUBS, wait="networkidle")
    page = tab.page
    form, cookies = page.locator("form.g-feedback"), page.get_by_role("button", name="Manage cookies")
    accept = page.get_by_role("button", name="Accept")
    journey.step(
        "Consent required", page,
        want="the WCP banner offers Accept, the footer offers Manage cookies, no feedback form, no request to Google",
        saw=f"Accept {shown(accept)}, Manage cookies {shown(cookies)}, feedback {shown(form)}, "
        f"{len(google(tab))} Google requests",
        ok=accept.is_visible() and cookies.is_visible() and not form.is_visible() and not google(tab),
        region=page.locator("#cookie-banner"),
    )

    gtag = f"googletagmanager.com/gtag/js?id={sitefacts.analytics_property()}"
    try:
        with page.expect_request(lambda request: gtag in request.url, timeout=5000):
            accept.click()
        loaded = True
    except PlaywrightTimeoutError:
        loaded = False
    journey.step(
        "Accept", page, want=f"Google Analytics loads ({gtag}) and the feedback form appears",
        saw=f"gtag.js {'requested' if loaded else 'not requested'}, feedback {shown(form)}", ok=loaded and form.is_visible(),
        region=form,
    )

    form.get_by_role("button", name="Yes").click()
    thanks = form.locator(".g-feedback__thanks")
    issue = thanks.get_by_role("link", name="Open a GitHub issue").get_attribute("href") or ""
    events = page.evaluate("() => window.dataLayer.map(entry => Array.from(entry)).filter(entry => entry[1] === 'feedback')")
    sent = [{"page": siteserver.BASE_PATH + path.removeprefix("/"), "data": 1}]
    repo_issues = sitefacts.config()["repo_url"] + "/issues/new?title="
    ok = thanks.is_visible() and not form.get_by_role("button", name="Yes").is_visible()
    ok = ok and [event[2] for event in events] == sent and issue.startswith(repo_issues)
    journey.step(
        "Vote", page,
        want=f"Yes hides the buttons, thanks the reader, links {repo_issues}..., and sends event feedback {sent[0]}",
        saw=f"thanks {shown(thanks)}, events {[event[2] for event in events]}, issue link {issue[:80]}", ok=ok, region=form,
    )

    count_calls = "() => { window.manageCalls = 0; WcpConsent.siteConsent.manageConsent = () => window.manageCalls++; }"
    page.evaluate(count_calls)
    cookies.scroll_into_view_if_needed()
    cookies.click()
    calls = page.evaluate("() => window.manageCalls")
    # The theme scrolls smoothly, so the position is read once the scroll stops.
    top = settled(lambda: page.evaluate("() => window.scrollY"))
    journey.step(
        "Manage cookies", page, want="the footer button opens the WCP consent manager and scrolls to the top",
        saw=f"manageConsent called {calls} times; scrollY {top}", ok=calls == 1 and top == 0,
    )


def copy_and_print(journey: Journey) -> None:
    path = sitefacts.risk_page("MCP03")
    entry = risk("MCP03")
    page = journey.open(path).page
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    button = page.get_by_role("button", name="Copy page as Markdown")
    journey.step(
        "Copy button", page, want="a Copy page as Markdown button in the page actions above the title",
        saw=f"button {shown(button)}",
        ok=button.is_visible(),
    )

    review = page.locator("article li.task-list-item")
    review.first.click(position={"x": 60, "y": 10})
    button.click()
    status = settled(lambda: words(page.locator(".g-copy-page__status")), ready=bool)
    # The Windows clipboard hands text back with CRLF line endings.
    markdown = page.evaluate("navigator.clipboard.readText()").replace("\r\n", "\n")
    (journey.folder / "copied-page.md").write_text(markdown, encoding="utf-8")
    start = f"# {entry['id']}: {entry['title']}\n\nSource: {journey.url(path)}\n"
    ticks = [len(re.findall(rf"^- \[{mark}\] ", markdown, re.M)) for mark in ("x", " ")]
    ok = status == "Page copied as Markdown" and markdown.startswith(start)
    ok = ok and "| --- |" in markdown and "[[" not in markdown and ticks == [1, review.count() - 1]
    journey.step(
        "Copy page", page,
        want=f"status 'Page copied as Markdown'; the clipboard starts {start!r}, has tables and no [[tokens]], and "
        f"shows the one ticked review item as [x] and the other {review.count() - 1} as [ ]",
        saw=f"status {status!r}; clipboard starts {markdown[:len(start)]!r}; {ticks[0]} [x] and {ticks[1]} [ ] items; "
        f"{len(markdown)} characters in copied-page.md",
        ok=ok,
    )

    page.emulate_media(media="print")
    chrome = [element.evaluate("e => e.className") for element in page.locator(CHROME).all() if element.is_visible()]
    article = page.locator("article").first.is_visible()
    page.pdf(path=journey.folder / "risk-page.pdf")
    journey.step(
        "Print a risk page", page, want="print shows the article without the site header or navigation (risk-page.pdf)",
        saw=f"article {'shown' if article else 'hidden'}; chrome shown: {chrome or 'none'}", ok=article and not chrome,
    )

    source = (sitefacts.DOCS / "start" / "baseline.md").read_text(encoding="utf-8")
    items = len(re.findall(r"^\s*- \[ \] ", source, re.M))
    page = journey.open("/start/baseline/").page
    boxes = page.locator("article input[type=checkbox]")
    progress = page.get_by_role("status").filter(has_text=" done")
    reset = page.get_by_role("button", name="Reset progress")
    names = boxes.evaluate_all("boxes => boxes.map(box => box.getAttribute('aria-label') || '')")
    enabled = boxes.evaluate_all("boxes => boxes.every(box => !box.disabled)")
    journey.step(
        "Baseline checklist", page,
        want=f"{items} checklist items from start/baseline.md, each checkbox named by its item and clickable; "
        f"the progress line reads '0 of {items} done'",
        saw=f"{len(names)} checkboxes, {sum(map(bool, names))} named, {'all' if enabled else 'not all'} clickable; "
        f"progress {words(progress)!r}",
        ok=len(names) == items and all(names) and enabled and words(progress) == f"0 of {items} done",
        region=boxes.first.locator("xpath=ancestor::ul[1]"),
    )

    page.locator("article li.task-list-item").first.click(position={"x": 60, "y": 10})
    ticked = boxes.evaluate_all("boxes => boxes.map(box => box.checked)")
    journey.step(
        "Tick an item", page, want=f"a click on the first item's text ticks its box; progress '1 of {items} done'",
        saw=f"ticked items {[index + 1 for index, on in enumerate(ticked) if on]}; progress {words(progress)!r}",
        ok=ticked == [True] + [False] * (items - 1) and words(progress) == f"1 of {items} done",
        region=boxes.first.locator("xpath=ancestor::ul[1]"),
    )

    page.reload()
    ticked = boxes.evaluate_all("boxes => boxes.map(box => box.checked)")
    journey.step(
        "Ticks stay after a reload", page, want=f"after a reload the first box is still ticked; progress '1 of {items} done'",
        saw=f"ticked items {[index + 1 for index, on in enumerate(ticked) if on]}; progress {words(progress)!r}",
        ok=ticked == [True] + [False] * (items - 1) and words(progress) == f"1 of {items} done",
        region=boxes.first.locator("xpath=ancestor::ul[1]"),
    )

    page.emulate_media(media="print")
    chrome = [element.evaluate("e => e.className") for element in page.locator(CHROME).all() if element.is_visible()]
    page.pdf(path=journey.folder / "baseline.pdf")
    journey.step(
        "Print the checklist", page,
        want="the checklist prints its one tick without the site header, navigation, or Reset progress button (baseline.pdf)",
        saw=f"chrome shown: {chrome or 'none'}; Reset progress {shown(reset)}", ok=not chrome and not reset.is_visible(),
    )

    page.emulate_media(media="screen")
    reset.click()
    ticked = boxes.evaluate_all("boxes => boxes.map(box => box.checked)")
    restore = page.get_by_role("button", name="Restore progress")
    journey.step(
        "Reset progress", page,
        want=f"Reset progress clears every box; progress '0 of {items} done'; the button now reads Restore progress",
        saw=f"{sum(ticked)} boxes ticked; progress {words(progress)!r}; Restore progress {shown(restore)}",
        ok=not any(ticked) and words(progress) == f"0 of {items} done" and restore.is_visible(),
        region=progress.locator("xpath=.."),
    )


FEATURES: dict[str, Callable[[Journey], None]] = {
    "search": search,
    "risk-page": risk_page,
    "azure-services": azure_services,
    "navigation": navigation,
    "consent-and-feedback": consent_and_feedback,
    "copy-and-print": copy_and_print,
}


def drive(feature: str, browser: Browser, base_url: str, folder: Path, context: str) -> bool:
    """Run one feature's journey and write its journey.md. True when every step passed."""
    journey = Journey(browser, base_url, folder)
    failure = "the journey stopped before its last step"
    try:
        FEATURES[feature](journey)
        failure = ""
    except StepFailed as error:
        failure = str(error)
    except Exception as error:
        # A handle that never appeared, or a fact missing from the data files; the traceback shows where.
        traceback.print_exc()
        failure = journey.record_error(error)
    finally:
        journey.write(feature, context, failure)
        journey.close()
    return not failure
