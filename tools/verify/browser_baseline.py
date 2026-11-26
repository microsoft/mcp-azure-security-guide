"""Screenshot every page of a built site and scan it with axe-core, for the visual and accessibility baseline.

Serves SITE_DIR on the first free port from 8601 to 8610, blocks every request to another host, and
sets light or dark mode by emulating prefers-color-scheme. Writes
screenshots/<page-key>__<width>__<scheme>.png and a11y.json to --out, then prints the serious and
critical axe violations per page as a Markdown table. Install the browser and axe-core first:
    python -m playwright install chromium
    npm install axe-core --prefix .scratch/baseline

Usage: python tools/verify/browser_baseline.py SITE_DIR [--out .scratch/baseline] [--axe PATH]
"""

from __future__ import annotations

import argparse
import functools
import itertools
import json
import sys
import threading
from collections import defaultdict
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import Page, Route, sync_playwright

import sitecheck

SCREENSHOT_WIDTHS = (390, 768, 1280)
AXE_WIDTHS = (1280, 390)
SCHEMES = ("light", "dark")
VIEWPORT_HEIGHT = 900
PORTS = range(8601, 8611)
REPORTED_IMPACTS = ("critical", "serious")


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:
        pass


def serve(site: Path) -> ThreadingHTTPServer:
    handler = functools.partial(QuietHandler, directory=str(site))
    for port in PORTS:
        try:
            return ThreadingHTTPServer(("127.0.0.1", port), handler)
        except OSError:
            continue
    sys.exit(f"no free port from {PORTS.start} to {PORTS.stop - 1}")


def capture(site: Path, shots: Path, axe: Path) -> list[dict]:
    """Take every screenshot and return one record per axe scan."""
    pages = sitecheck.pages(site)
    server = serve(site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}/"
    print(f"Serving {site} at {origin}", flush=True)

    def local_only(route: Route) -> None:
        if route.request.url.startswith(origin):
            route.continue_()
        else:
            route.abort()

    scans = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            for scheme, width in itertools.product(SCHEMES, SCREENSHOT_WIDTHS):
                viewport = {"width": width, "height": VIEWPORT_HEIGHT}
                context = browser.new_context(viewport=viewport, color_scheme=scheme)
                context.route("**/*", local_only)
                tab = context.new_page()
                for path in pages:
                    tab.goto(origin + path.removeprefix("/"), wait_until="networkidle")
                    tab.screenshot(path=shots / f"{sitecheck.page_key(path)}__{width}__{scheme}.png", full_page=True)
                    if width in AXE_WIDTHS:
                        scans.append({"page": path, "width": width, "scheme": scheme, **scan(tab, axe)})
                context.close()
                print(f"  {scheme} {width}px: {len(pages)} pages", flush=True)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    return scans


def scan(tab: Page, axe: Path) -> dict:
    """axe-core violations on the open page, and the body background that shows which color scheme applied."""
    tab.add_script_tag(path=axe)
    return {
        "background": tab.evaluate("getComputedStyle(document.body).backgroundColor"),
        "axe": tab.evaluate("axe.run(document, {resultTypes: ['violations']})"),
    }


def summary(scans: list[dict]) -> str:
    """Markdown table of critical and serious violations per page and run."""
    runs = [f"{width} {scheme}" for width in AXE_WIDTHS for scheme in SCHEMES]
    cells: dict[str, dict[str, str]] = defaultdict(dict)
    rules: dict[str, set[str]] = defaultdict(set)
    for record in scans:
        found = [v for v in record["axe"]["violations"] if v["impact"] in REPORTED_IMPACTS]
        counts = [sum(v["impact"] == impact for v in found) for impact in REPORTED_IMPACTS]
        cells[record["page"]][f"{record['width']} {record['scheme']}"] = " / ".join(map(str, counts))
        rules[record["page"]].update(f"{v['id']} ({v['impact']})" for v in found)
    lines = [
        "| Page | " + " | ".join(runs) + " | Rule ids |",
        "|---|" + "---|" * len(runs) + "---|",
    ]
    for page, row in cells.items():
        counts = " | ".join(row.get(run, "-") for run in runs)
        lines.append(f"| {page} | {counts} | {', '.join(sorted(rules[page])) or 'none'} |")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Screenshot and axe-scan every page of a built site.")
    parser.add_argument("site", type=Path, help="built site directory")
    parser.add_argument("--out", type=Path, default=sitecheck.REPO / ".scratch" / "baseline")
    axe = sitecheck.REPO / ".scratch" / "baseline" / "node_modules" / "axe-core" / "axe.min.js"
    parser.add_argument("--axe", type=Path, default=axe, help="axe.min.js from the axe-core npm package")
    args = parser.parse_args()

    shots = args.out / "screenshots"
    shots.mkdir(parents=True, exist_ok=True)
    scans = capture(args.site, shots, args.axe)
    (args.out / "a11y.json").write_text(json.dumps(scans, indent=1), encoding="utf-8")
    backgrounds = {scheme: sorted({s["background"] for s in scans if s["scheme"] == scheme}) for scheme in SCHEMES}
    print(f"Body background by scheme: {backgrounds}")
    print(f"Wrote {len(list(shots.glob('*.png')))} screenshots and {len(scans)} axe scans to {args.out}")
    print("Critical / serious violations (rules) per page:\n")
    print(summary(scans))


if __name__ == "__main__":
    main()
