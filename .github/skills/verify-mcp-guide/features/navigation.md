# Navigation

Readers move through the guide with the header tabs on wide screens and the menu drawer on phones. Old URLs and old anchors still land on the right page, and the specification bar at the top names the MCP specification version the guide follows.

## Sub-features

- `nav-tabs` shows one header tab for each top-level section in `mkdocs.yml`.
- `nav-tab-open` opens a section from its tab and marks that tab active.
- `nav-phone-drawer` reaches a page with two taps on a phone: the menu button, then the page's link.
- `nav-redirect` sends an old risk URL, such as `/mcp/mcp03/`, to the current page.
- `nav-moved-anchor` sends an old home page anchor to its new page, following `moved_anchors.yml`.
- `nav-specbar` names the MCP specification version in the bar at the top of every page.
- `nav-specbar-dismiss` hides the bar when the reader clicks its X, and keeps it hidden on later pages.

## How to get to it (user POV)

- Choose a header tab on a screen 1220 px or wider.
- Tap the menu button, `header label[for='__drawer']`, on a phone.
- Open an old link to a risk page or to a home page section.
- Read the bar above the header, and choose its X to dismiss it.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive navigation --run <run>`. The journey runs the steps below in order.

- **Header tabs.** Open `/` at 1280 by 800. The links in the navigation named `Tabs` read the top-level `nav` labels in `mkdocs.yml`: `Home`, `Start here`, `Adoption`, `OWASP MCP Top 10`, and `Workshop`.
- **Open a tab.** Choose the `OWASP MCP Top 10` tab. `/mcp/` opens, and `.md-tabs__item--active` reads `OWASP MCP Top 10`.
- **Two taps on a phone.** Open the MCP03 page at 390 by 844. Tap `header label[for='__drawer']`, then tap the link to `/adoption/build/testing/` in the navigation named `Navigation`. That page opens.
- **Old URL.** Open `/mcp/mcp03/`. The redirect page sends the browser to `/mcp/mcp03-tool-poisoning/`.
- **Moved anchor.** Open the first `index.md#...` entry in `moved_anchors.yml` on the home page: today `/#what-is-the-model-context-protocol-mcp`. The browser lands on `/adoption/when-to-use-mcp/#overview`.
- **Specification bar.** Open `/`. `.g-specbar` reads `Aligned with MCP specification 2026-07-28`, where the version is `spec_version` under `extra.guide_site` in `mkdocs.yml`.
- **Dismiss the bar.** Click the X, the button named `Don't show this again`, then open `/mcp/`. The bar stays hidden.

## Gotchas

- Product bug seen at 08ff1ca: `.g-specbar` covers the X at 1280 px and at 390 px. A real click lands on the bar, so the bar never hides, and the `Dismiss the bar` step fails with `<div class="g-specbar">…</div> intercepts pointer events`. A synthetic `dispatch_event("click")` on the button would pass and hide the bug. Keep the real click.
- Material shows the header tabs only from 1220 px. `tests/e2e/test_layout.py` expects them at 768 px, and that test fails at 08ff1ca. The journey checks the tabs at 1280 px.
- The drawer also holds links to sections of the current page. Pick a link whose URL has no `#`.
- A redirect page and a moved anchor change the URL after the first page loads. Wait for the final URL, not for the load event.
- Dismissing the bar is stored in the browser's local storage, so it lasts only within one browser context.
