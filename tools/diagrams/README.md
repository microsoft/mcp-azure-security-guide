# Diagram engine

`tools/diagrams` builds the guide's diagrams from JavaScript data specs in `specs/`. Each spec produces two SVG files in `docs/diagrams/`: `<name>.svg` for wide layouts and `<name>.narrow.svg` for narrow layouts, plus an entry in `docs/diagrams/manifest.json`. The engine runs on Node.js 22 ES modules with zero dependencies.

Read the [diagram style guide](../../CONTRIBUTING.md#diagrams-and-the-diagram-style-guide) for strokes, corner radii, palette token mappings, and visual conventions.

## Build, check, and test

Run these commands from the repository root to regenerate, verify, and test diagrams:

```sh
node tools/diagrams/build.mjs             # write the SVG files and manifest.json
node tools/diagrams/build.mjs --check     # exit 1 if the committed files are out of date
node --test "tools/diagrams/*.test.mjs"   # run the tests
```

Commit the generated SVGs and `manifest.json` with the spec. Output is deterministic, so `--check` fails only when a generated file is missing or out of date, or when an SVG in `docs/diagrams/` has no matching spec. The build writes only `.svg` files and `manifest.json`. `test_diagram_text_is_large_enough_to_read` in `tests/e2e/test_layout.py` checks rendered diagram text at `390`, `768`, and `1280` against `14px` (narrow) and `11.4px` (wide).

## Write a spec

A spec is an ES module whose default export is a plain object. Name the file with lowercase letters, digits, and hyphens. This example is `specs/mcp07-solution.mjs`:

```js
export default {
  title: 'Token audience validation at the MCP gateway',
  description:
    'An MCP client requests a token for the HR MCP server from Microsoft Entra ID and receives a JSON Web Token with the HR audience claim. The MCP client sends the request with that token to Azure API Management. Azure API Management validates the audience claim and forwards the call to the HR MCP server inside a private network. When a caller sends the HR token to the Finance MCP server, Azure API Management blocks the request because the audience claim does not match.',
  grid: `
    client   entra
    apim     hr
    .        finance
  `,
  narrow: `
    entra    entra
    client   client
    apim     apim
    hr       finance
  `,
  nodes: [
    { id: 'client', label: 'MCP client', role: 'actor' },
    { id: 'entra', label: 'Microsoft Entra ID', sublabel: 'Identity provider', role: 'control' },
    { id: 'apim', label: 'Azure API Management', sublabel: 'MCP gateway', role: 'control' },
    { id: 'hr', label: 'HR MCP server' },
    { id: 'finance', label: 'Finance MCP server' },
  ],
  zones: [{ label: 'Private network', nodes: ['hr', 'finance'] }],
  edges: [
    { from: 'client', to: 'entra', label: 'Request HR token' },
    { from: 'entra', to: 'client', label: 'Token with HR audience' },
    { from: 'client', to: 'apim', label: 'Call with HR token' },
    { from: 'apim', to: 'hr', label: 'Audience validated' },
    { from: 'apim', to: 'finance', label: 'Audience mismatch', kind: 'blocked' },
  ],
};
```

Each spec accepts these fields:

| Field | Meaning |
|---|---|
| `title` | Short diagram title. Becomes the SVG `<title>`, the manifest title, and the figure caption. |
| `description` | Full-sentence text description. Becomes the SVG `<desc>` and the collapsible text description. Published diagrams must not leave this empty. |
| `grid` | Node layout for wide screens. See [Place nodes on the grid](#place-nodes-on-the-grid). |
| `narrow` | Optional grid for narrow screens. Without it, the engine transposes `grid`. |
| `nodes[].id` | Identifier used in grids, zones, and edges. Must start with a letter and use letters, digits, and hyphens. |
| `nodes[].label` | Bold title of the node. |
| `nodes[].sublabel` | Optional secondary text as a string or array of strings. Each array item starts a new line. |
| `nodes[].items` | Optional non-empty array of strings drawn as a left-aligned bulleted list. |
| `nodes[].role` | Visual role (`actor`, `attacker`, `component`, `control`, `data`, or `boundary-note`). Defaults to `component`. |
| `zones[].label` | Text on the zone tab. |
| `zones[].nodes` | Non-empty array of node IDs enclosed by the zone. |
| `edges[].from`, `edges[].to` | Connected node IDs, which must differ. The arrowhead or stop bar sits at `to`. |
| `edges[].label` | Optional text drawn in a pill on the line. |
| `edges[].kind` | Edge kind (`flow`, `attack`, `blocked`, `control`, or `telemetry`). Defaults to `flow`. A `blocked` edge ends in a stop bar instead of an arrowhead. |
| `edges[].twoWay` | Set to `true` to draw arrowheads at both ends. A `blocked` edge cannot be two-way. |
| `edges[].step` | Optional whole number starting at `1` for `attack` and `blocked` edges. |

The build rejects unknown fields, unknown IDs, and duplicate IDs with an error that names the problem.

### Step numbers

`attack` and `blocked` edges mark attack steps with a numbered circle in the risk color. On a labeled edge, the circle sits at the start of the label pill. On an unlabeled edge, the circle sits on the line near the source node.

An edge uses its `step` field when set. Otherwise it takes its 1-based position among all `attack` and `blocked` edges in the spec. Setting `step` on any other edge kind fails the build.

## Place nodes on the grid

The grid works like CSS `grid-template-areas`:

- Each line is a row with space-separated cells.
- A `.` marks an empty cell.
- Repeat a node ID across a solid rectangle, such as `telem telem telem telem`, to span cells.
- Place every node in the grid.

All node columns share one width, and all nodes in a row share one height. Edges travel through cell gaps and empty cells without leaving the grid. An empty row or column becomes a narrow routing corridor, so add one when an edge needs space to go around a node.

A zone wraps the cells of its listed nodes and must not cover an unlisted node. Two zones must stay separate or nest completely inside one another.

The engine routes every edge automatically:

- Edges run straight between facing sides when the path is clear.
- Unlabeled one-way edges of the same kind on the same side share a trunk before splitting.
- Edges prefer the reading direction, left to right in wide layouts and top to bottom in narrow layouts.
- A straight vertical edge between nodes at least 200 units wide enters a zone top edge at three quarters of their shared width to keep the top-left corner clear for the zone tab.
- A zone tab sits in the top-left corner. If an edge crosses that corner, the tab shifts along the top edge or wraps to another line. If neither fits, edges route around the tab.

### Narrow layout

Narrow layouts are `360` units wide with `15px` text, so text stays at least `14px` tall at the `350px` width `diagrams.test.mjs` checks. Below `480px`, `.g-diagram__art` extends `1.5rem` into the side gutters while the rules, caption, and links stay in the text column. In Chromium, the narrow drawing renders `360px` wide (`15px` text) at `390px` and `350px` (`14.6px`) at `360px`. A phone scrollbar takes no room, so real phones keep `360px` and hold the `14px` floor from a `360px` screen up. Wide drawings keep smallest text at `11.6px` at `768px` and `12.7px` at `1280px`.

Without a `narrow` grid, the engine transposes `grid`. Narrow layouts fit two node columns well. Write an explicit `narrow` grid when transposition creates more columns or when edges need corridors. Both grids must place every node.

## Text limits

A label wraps to at most 3 lines, a sublabel to at most 4, and each item to at most 2. The engine balances lines and keeps a lone `/`, `&`, or dash with the preceding word. If a single word exceeds its box width or text exceeds its line limit, the build fails and reports the node, text, and available width. Shorten the text or span more grid columns.

Edge labels sit on the longest straight segment, clear of arrowheads and bends. When space is tight, the engine widens surrounding gaps and recalculates. If a label or step number still does not fit after 16 passes, the build fails and names the edge.

Wide layouts target `800` units with `15px` labels, `14px` body text, and `13px` zone tabs. A five-column wide grid with labeled edges grows past `900` units and triggers the `52.5rem` container breakpoint earlier. Keep wide grids with labeled edges to four columns or split them across two rows.

## How the hook uses the output

`docs/diagrams/manifest.json` maps each diagram name to `{title, description, wide: {width, height}, narrow: {width, height}}`. The `<!-- guide:diagram NAME -->` marker renders `overrides/partials/guide/diagram.html`, which wraps both inline SVGs in `<figure class="g-diagram" id="diagram-NAME">` with a caption, a collapsible text description, and a link to the full-size SVG. The hook fails the build if the manifest entry or its `description` is missing.

`docs/stylesheets/guide/components-b.css` uses container queries on `g-figure` to show one SVG wrapper at a time:

```css
.typography .g-diagram__art--narrow { display: none; }
@container g-figure (max-width: 43.75rem) {
  .typography .g-diagram__art--wide { display: none; }
  .typography .g-diagram__art--narrow { display: block; }
}
@container g-figure (max-width: 52.5rem) {
  .typography .g-diagram__art--wide:has(> svg:is([width^="9"], [width^="10"], [width^="11"], [width^="12"])) { display: none; }
  .typography .g-diagram__art--wide:has(> svg:is([width^="9"], [width^="10"], [width^="11"], [width^="12"])) + .g-diagram__art--narrow { display: block; }
}
```

Each SVG root carries `class="dg-root dg-wide"` or `class="dg-root dg-narrow"`, `role="img"`, `<title>`, and `<desc>`. Hiding the inactive wrapper with `display: none` removes the hidden SVG from the accessibility tree.

Inline `<style>` blocks apply page-wide, so all classes use the `dg-` prefix and share identical rules. Element and marker IDs include the diagram name and layout, such as `dg-mcp07-solution-w-title` and `dg-attack-flow-w-stop`, so multiple diagrams coexist on one page.

Every color uses a `--dg-*` CSS variable with a light fallback and a `prefers-color-scheme:dark` fallback block for standalone viewing on GitHub. See [Diagram palette token mapping](../../CONTRIBUTING.md#diagram-palette-token-mapping) for the full variable-to-token table.

## Files

This directory contains the engine, specs, fixtures, and unit tests:

| File | Contents |
|---|---|
| `build.mjs` | CLI entry point, `renderDiagram`, and `renderAll` |
| `layout.mjs` | Spec parsing, step numbering, text measurement and wrapping, grid placement, tabs, label pills, and step badges |
| `route.mjs` | Edge routing |
| `svg.mjs` | SVG rendering and color variables |
| `specs/` | Published diagrams |
| `fixtures/` | Unpublished test diagrams |
| `diagrams.test.mjs` | Engine unit tests |
