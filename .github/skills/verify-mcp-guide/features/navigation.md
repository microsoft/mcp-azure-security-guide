# Navigation

Readers move through the guide with header tabs on wide screens and with the Menu button on phones and tablets. Old URLs and moved anchors redirect to current pages, and the top specification bar names the MCP specification version the guide follows.

## Sub-features

This journey covers seven behaviors:

- `nav-tabs` shows one header tab for each top-level section in `properdocs.yml`, and the site title links the home page.
- `nav-phone-drawer` reaches a page in two taps on a phone, first the Menu button and then the page link.
- `nav-redirect` redirects an old risk URL, such as `/mcp/mcp03/`, to the current page.
- `nav-moved-anchor` redirects an old home page anchor to its new page according to `moved_anchors.yml`.
- `nav-specbar` names the MCP specification version in the bar at the top of every page.
- `nav-specbar-dismiss` hides the bar when the reader clicks its close button and keeps it hidden on later pages.
- `nav-tab-open` opens a section from its tab and marks that tab active.

## How to get to it (user POV)

Readers use four navigation paths:

- Choose a header tab, or the site title for the home page, on a screen 1024 px or wider.
- Tap the button named `Toggle Menu` on a narrower screen.
- Open an old link to a risk page or to a home page section.
- Read the bar above the header, and choose its close button to dismiss it.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive navigation --run <run>`.

The journey runs seven steps in order:

1. **Header tabs.** Open `/` at 1280 by 800. The links in the navigation named `Tabs` match the top-level `nav` sections in `properdocs.yml`, read by `sitefacts.nav_sections()`: `Start here`, `Adoption`, `OWASP MCP Top 10`, and `Workshop`. The header link named for `site_name` opens `/`.
2. **Two taps on a phone.** Open the MCP03 page at 390 by 844. Tap the button named `Toggle Menu`, then tap the link to `/adoption/build/testing/` in the navigation named `Navigation` inside the dialog named `Menu`. That page opens.
3. **Old URL.** Open `/mcp/mcp03/`. The redirect sends the browser to `/mcp/mcp03-tool-poisoning/`.
4. **Moved anchor.** Open the first `index.md#...` entry in `moved_anchors.yml` on the home page, currently `/#what-is-the-model-context-protocol-mcp`. The browser lands on `/adoption/when-to-use-mcp/#overview`.
5. **Specification bar.** Open `/`. `.g-specbar` reads `Aligned with MCP specification 2026-07-28`, using `spec_version` under `extra.guide_site` in `properdocs.yml`.
6. **Dismiss the bar.** Click the button named `Don't show this again`, then open `/mcp/`. `.g-specbar` stays hidden.
7. **Open a tab.** Open `/` and choose the `OWASP MCP Top 10` tab. `/mcp/` opens, and it is the only tab that `sitefacts.ACTIVE_TAB` matches.

## Gotchas

Watch for these navigation behaviors when debugging failures:

- The close button sits beside `.g-specbar` in `aside.g-announce`, so a real click on `Don't show this again` dismisses the bar at 1280 px and 390 px. Keep the real click in the journey because a synthetic `dispatch_event("click")` would hide a stacking regression.
- shadcn shows the header tabs from its `lg` breakpoint, 1024 px, and the Menu button below it. This journey checks the tabs at 1280 px. `tests/e2e/test_layout.py` checks that they fit at 1024 px and that the Menu names every section at 1023 px.
- The phone menu shows each section as a muted label with its pages below in nav order. Like the desktop sidebar, it lists the index page first. `docs/javascripts/guide.js` sets `--g-menu-top` on `#bottom-sidebar` so the menu opens 2 px under the header, and resets `#burger-button` when the dialog closes.
- On desktop, the sidebar lists the active section's index page as its first item under its own title and drops the theme's blurred fades so every visible link stays clickable.
- Below 864 px, `.g-specbar` hides `Aligned with` and the review date. Below 640 px, it also hides the edition so the bar stays on one line.
- The bar runs from navy to light pink. The gradient's stops move with those width ranges so the white text stays on the navy-to-orchid run and the pink lies past it, behind the navy dismiss button. `tests/e2e/test_chrome.py` measures each glyph, the dismiss icon, and both focus rings against the pixels behind them, so check it after any change to the bar's words or stops.
- Redirect pages and moved anchors update the URL after the first page loads. Wait for the final URL rather than the load event.
- Dismissing the bar stores state in browser local storage, so it persists only within one browser context.
- `overrides/templates/header_navigation.html` marks the open section tab with `aria-current="page"` on its first page and `aria-current="true"` on deeper pages. `base.css` renders the open tab in text color and semibold weight with no pill fill. Among navigation links, only the desktop header tabs carry `aria-current`. The phone menu marks no current section. The adoption journey stepper marks its current step with `aria-current="step"`.
