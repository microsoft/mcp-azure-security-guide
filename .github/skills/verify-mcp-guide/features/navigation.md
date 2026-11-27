# Navigation

Readers move through the guide with header tabs on tablet and desktop screens and with the menu drawer on phones. Old URLs and moved anchors redirect to current pages, and the top specification bar names the MCP specification version the guide follows.

## Sub-features

This journey covers seven behaviors:

- `nav-tabs` shows one header tab for each top-level section in `properdocs.yml`.
- `nav-tab-open` opens a section from its tab and marks that tab active.
- `nav-phone-drawer` reaches a page in two taps on a phone, first the menu button and then the page link.
- `nav-redirect` redirects an old risk URL, such as `/mcp/mcp03/`, to the current page.
- `nav-moved-anchor` redirects an old home page anchor to its new page according to `moved_anchors.yml`.
- `nav-specbar` names the MCP specification version in the bar at the top of every page.
- `nav-specbar-dismiss` hides the bar when the reader clicks its close button and keeps it hidden on later pages.

## How to get to it (user POV)

Readers use four navigation paths:

- Choose a header tab on a screen 768 px or wider.
- Tap the menu button, `header label[for='__drawer']`, on a phone.
- Open an old link to a risk page or to a home page section.
- Read the bar above the header, and choose its close button to dismiss it.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive navigation --run <run>`.

The journey runs seven steps in order:

1. **Header tabs.** Open `/` at 1280 by 800. The links in the navigation named `Tabs` match the top-level `nav` labels in `properdocs.yml`: `Home`, `Start here`, `Adoption`, `OWASP MCP Top 10`, and `Workshop`.
2. **Open a tab.** Choose the `OWASP MCP Top 10` tab. `/mcp/` opens, and `.md-tabs__item--active` reads `OWASP MCP Top 10`.
3. **Two taps on a phone.** Open the MCP03 page at 390 by 844. Tap `header label[for='__drawer']`, then tap the link to `/adoption/build/testing/` in the navigation named `Navigation`. That page opens.
4. **Old URL.** Open `/mcp/mcp03/`. The redirect sends the browser to `/mcp/mcp03-tool-poisoning/`.
5. **Moved anchor.** Open the first `index.md#...` entry in `moved_anchors.yml` on the home page, currently `/#what-is-the-model-context-protocol-mcp`. The browser lands on `/adoption/when-to-use-mcp/#overview`.
6. **Specification bar.** Open `/`. `.g-specbar` reads `Aligned with MCP specification 2026-07-28`, using `spec_version` under `extra.guide_site` in `properdocs.yml`.
7. **Dismiss the bar.** Click the button named `Don't show this again`, then open `/mcp/`. `.g-specbar` stays hidden.

## Gotchas

Watch for these navigation behaviors when debugging failures:

- Commit `dc0c398` placed `.md-banner__button` above `.g-specbar`, so a real click on `Don't show this again` dismisses the bar at 1280 px and 390 px. Keep the real click in the journey because a synthetic `dispatch_event("click")` would hide a stacking regression.
- Material hides header tabs below 1220 px by default, and `docs/stylesheets/guide.css` overrides that breakpoint to show them from 768 px (`48em`). This journey checks tabs at 1280 px, and `tests/e2e/test_layout.py` checks them at 768 px.
- The phone drawer also holds links to sections on the current page. Pick a link whose URL has no `#`.
- Redirect pages and moved anchors update the URL after the first page loads. Wait for the final URL rather than the load event.
- Dismissing the bar stores state in browser local storage, so it persists only within one browser context.
