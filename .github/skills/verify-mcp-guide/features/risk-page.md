# Risk page

Each OWASP MCP Top 10 risk page opens with a banner built from `risks.yml`, renders attack and solution diagrams, explains Azure capabilities with status badges whose hover cards hold each check date, source, and note, links to related risks, and ends with a card for the next risk. This journey drives the MCP03 page.

## Sub-features

This journey covers seven behaviors:

- `risk-banner` shows the section label, risk id and title, summary, coverage badge with its old anchor, and service chips.
- `risk-diagram` shows the wide drawing on wide screens and the narrow drawing on phones.
- `risk-diagram-text` opens a text description of the diagram.
- `risk-diagram-full` opens the diagram as a full-size SVG file.
- `risk-status-card` opens a status badge's hover card on hover and closes it with Escape.
- `risk-related` lists the related risks from `risks.yml`, except the pages the pager links, and opens them.
- `risk-next` ends the page with one card for the next risk, described by its summary, and opens it.

## How to get to it (user POV)

Readers reach a risk page in four ways:

- Choose the `OWASP MCP Top 10` tab, then choose a risk in the menu.
- Choose a risk card on the home page or a risk row in the matrix on `/mcp/`.
- Search for the risk id or title.
- Open an old URL such as `/mcp/mcp03/`, which redirects to the risk page. The navigation journey covers redirects.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive risk-page --run <run>`.

The journey runs eleven steps in order:

1. **Banner.** Open `/mcp/mcp03-tool-poisoning/` at 1440 by 900. In `header.g-banner--risk`, check that `.g-banner__eyebrow` reads `OWASP MCP Top 10`, the h1 reads `MCP03: Tool Poisoning`, and `.g-banner__summary` holds the MCP03 `summary`. Check that `.g-badge` reads the `coverage_levels` label `Partial` with id `legacy_coverage_slug`, and `.g-chip--service` labels match the `short` names of MCP03 `services` in order.
2. **Diagram.** Inspect `figure#diagram-mcp03-attack`. Its `figcaption` reads the `title` from `docs/diagrams/manifest.json`. `.g-diagram__art--wide` shows and `.g-diagram__art--narrow` stays hidden.
3. **Text description.** Choose the `Text description` summary. `details.g-diagram__desc` opens and shows the manifest `description`.
4. **Full-size diagram.** Choose the link named `Open full-size diagram`. The browser opens `diagrams/mcp03-attack.svg`, which answers 200 with `image/svg+xml`.
5. **Diagram on a phone.** Open `/mcp/mcp03-tool-poisoning/` at 390 by 844. `.g-diagram__art--narrow` shows and `.g-diagram__art--wide` stays hidden.
6. **Status card.** Return to the 1440 px page. Hover the status badge (`button.g-badge__label`) of the first `.g-cap` whose card holds a note, such as `Agent guardrail tool-call and tool-response scanning`. The `span.g-hovercard[popover]` whose id matches `popovertarget` opens and reads `Checked <checked> · Source page <note>` from that capability's entry in `azure_services.yml`, and its link goes to the entry's `source`.
7. **Close the card.** Press Escape. The card closes.
8. **Related risks.** Inspect the navigation named `Related pages`. `.g-next__risks .g-chip__id` reads the MCP03 `related` list in order without the previous and next pages in the nav, which the pager links: `MCP06` and `MCP08` (`MCP04` is the next page).
9. **Open a related risk.** Choose the first related chip. The MCP06 page opens, and its h1 starts with `MCP06`.
10. **Next page.** Open the MCP03 page again. `#bottom-navigation` holds one link named `Next: MCP04: Software Supply Chain Attacks and Dependency Tampering`, whose `aria-describedby` text is the MCP04 `summary`.
11. **Open the next page.** Choose the card. The MCP04 page opens, and its h1 starts with `MCP04`.

## Gotchas

Watch for these rendering details on risk pages:

- In `docs/stylesheets/guide/components-b.css`, container queries measure the figure content box inside its padding and border. Diagrams 900 to 1299 units wide switch to narrow below `52.5rem` (840 px), diagrams 830 to 879 units wide below `46.3rem`, and narrower ones below `43.75rem` (700 px). MCP03 figures take the 760 px page column (`--g-measure`) at 1280 px and at 1440 px. `mcp03-attack` (818 units) draws wide at both widths. The journey opens the page at 1440 px.
- CSS transforms the banner eyebrow to uppercase. Compare `text_content()`, not `inner_text()`.
- The banner's service chips link to each service's `url` on Microsoft Learn, not to the Azure services catalog. Risk banners and `Related pages` render `.g-chip` chips. `Related pages` has no documented cases, because the scenario box shows them. Its `Related risks` label links to the risk matrix on `/mcp/`, and its `OWASP framework crosswalk` label links to the crosswalk page. In running text, `[[svc:]]` and `[[risk:]]` render as plain links (`a.g-ref`). `[[cap:]]` renders a muted service link, the capability link, and a soft status badge. No badge prints its checked date. The date, the source, and the note sit in the badge's hover card, which `text_content()` includes and `inner_text()` leaves out while the card is closed. A small `i` inside the pill marks a badge whose card holds a note.
- The full-size SVG page has no `body` element. Take its ARIA snapshot from `:root`.
- Hover card ids count up through the page as `hovercard-<n>`. Read `popovertarget` instead of guessing the id.
