# Risk page

Each OWASP MCP Top 10 risk has a page that opens with a banner built from `risks.yml`, draws its attack and solution diagrams, explains Azure capabilities with notes in popovers, and links to related risks. The journey drives the MCP03 page.

## Sub-features

- `risk-banner` shows the section label, the risk id and title, the summary, the coverage badge with its old anchor, and the service chips.
- `risk-diagram` shows the wide drawing on a wide screen and the narrow drawing on a phone.
- `risk-diagram-text` opens a text description of the diagram.
- `risk-diagram-full` opens the diagram as a full-size SVG file.
- `risk-capability-note` opens a capability's note in a popover from its `i` button and closes it with Escape.
- `risk-related` lists the related risks from `risks.yml` and opens them.

## How to get to it (user POV)

- Choose the `OWASP MCP Top 10` tab, then a risk in the menu.
- Choose a risk card on the home page or a risk in the matrix on `/mcp/`.
- Search for the risk id or title.
- Open an old URL such as `/mcp/mcp03/`, which redirects here. The navigation journey covers redirects.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive risk-page --run <run>`. The journey runs the steps below in order.

- **Banner.** Open `/mcp/mcp03-tool-poisoning/` at 1440 by 900. In `header.g-banner--risk`, these all match the data: `.g-banner__eyebrow` reads the nav section label `OWASP MCP Top 10`, the h1 reads `MCP03: Tool Poisoning`, and `.g-banner__summary` holds the MCP03 `summary`. The `.g-badge` reads the `coverage_levels` label, `Partial`, and its id is `legacy_coverage_slug`. The `.g-chip--service` labels are the `short` names of the MCP03 `services`, in order.
- **Diagram.** In `figure#diagram-mcp03-attack`, the `figcaption` reads the `title` from `docs/diagrams/manifest.json`. `.g-diagram__art--wide` shows and `.g-diagram__art--narrow` is hidden.
- **Text description.** Choose the `Text description` summary. `details.g-diagram__desc` opens and shows the manifest `description`.
- **Full-size diagram.** Choose the link named `Open full-size diagram`. The browser opens `diagrams/mcp03-attack.svg`, which answers 200 with `image/svg+xml`.
- **Diagram on a phone.** Open the same page at 390 by 844. The narrow drawing shows and the wide drawing is hidden.
- **Capability note.** Go back to the 1440 px page and choose the first `button.g-cap__info`, named `Note on Agent guardrail tool-call and tool-response scanning`. The `span.g-cap__note[popover]` whose id is in the button's `popovertarget` is open and shows that capability's `note` from `azure_services.yml`.
- **Close the note.** Press Escape. The popover closes.
- **Related risks.** In the navigation named `Related pages`, `.g-next__risks .g-chip__id` reads the MCP03 `related` list in order: `MCP04`, `MCP06`, `MCP08`.
- **Open a related risk.** Choose the first related chip. The MCP04 page opens, and its h1 starts with `MCP04`.

## Gotchas

- A figure switches to its narrow drawing when it is narrower than 42rem. At 1280 px the MCP03 figures are 792 px wide, so desktop readers at that width see the narrow drawing too. Use 1440 px to see the wide drawing.
- CSS sets the banner eyebrow in capitals. Compare `text_content()`, not `inner_text()`.
- The banner's service chips link to each service's `url` on Microsoft Learn, not to the Azure services catalog.
- The full-size SVG page has no `body` element. Take its ARIA snapshot from `:root`.
- Popover ids count up through the page as `<capability>-note-<n>`. Read `popovertarget` instead of guessing the id.
