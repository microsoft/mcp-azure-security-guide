# Diagram engine

`tools/diagrams` builds the guide's diagrams from JavaScript data specs in `specs/`. Each spec produces two SVG files in `docs/diagrams/`: `<name>.svg` for wide layouts and `<name>.narrow.svg` for narrow layouts, plus an entry in `docs/diagrams/manifest.json`. The engine runs on Node.js 22 ES modules with zero dependencies.

This file (together with `docs/stylesheets/guide/tokens.css` and `tools/diagrams/svg.mjs`) is the source of truth for diagram strokes, corner radii, palette tokens, and visual conventions.

## Build, check, and test

Run these commands from the repository root to regenerate, verify, and test diagrams:

```sh
node tools/diagrams/build.mjs             # write the SVG files and manifest.json
node tools/diagrams/build.mjs --check     # exit 1 if the committed files are out of date
node --test "tools/diagrams/*.test.mjs"   # run the tests
```

Commit the generated SVGs and `manifest.json` with the spec. Output is deterministic, so `--check` fails only when a generated file is missing or out of date, or when an SVG in `docs/diagrams/` has no matching spec. The build writes only `.svg` files and `manifest.json`. `test_diagram_text_is_large_enough_to_read` in `tests/e2e/test_layout.py` checks rendered diagram text at `390`, `760`, `767`, `768`, and `1280` against `14px` (narrow) and `11.4px` (wide).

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
| `nodes[].label` | Title of the node (regular weight in the role's hue). |
| `nodes[].sublabel` | Optional secondary text as a string or array of strings. Each array item starts a new line. |
| `nodes[].items` | Optional non-empty array of strings drawn as a left-aligned bulleted list. |
| `nodes[].role` | Visual role (`actor`, `attacker`, `component`, `control`, `data`, or `boundary-note`). Defaults to `component`. Each semantic role pairs hue with a structural shape or pattern (`actor`: rounded tile with 3:1 outline; `control`: indigo tint with a 2-unit navy-to-indigo top bar; `data`: neutral cylinder; `attacker`: dashed red border on risk tint). |
| `nodes[].stack` | Optional boolean (`true` draws two offset background cards behind the tile for replicated services such as MCP servers). Defaults to `false`. |
| `zones[].label` | Quiet container label placed at the bottom right inside the zone (8 units from the right and bottom borders), one line by default, or two lines in a one-column narrow container when a downward exit crosses the label row. |
| `zones[].nodes` | Non-empty array of node IDs enclosed by the zone. |
| `zones[].kind` | Optional container kind (`group`, `vnet`, `subnet`, or `trust`). Defaults to `group`. All container borders are 1 px (`group`: solid neutral; `trust`: dashed neutral; `vnet`: solid blue on a subtle wash; `subnet`: dashed blue, radius 6, inset at least 8 units inside its parent VNet). |
| `edges[].from`, `edges[].to` | Connected node IDs, which must differ. Single-direction only (`twoWay` is rejected); arrows point from the initiator to the dependency with a small dot at `from` and a small arrowhead at `to`. |
| `edges[].label` | Optional regular-weight text drawn beside the line (never in a pill and never on the line). Labels of 16 characters or fewer stay on one line in wide layouts. |
| `edges[].kind` | Edge kind (`flow`, `attack`, `blocked`, `control`, or `telemetry`). Defaults to `flow`. A `blocked` edge carries a stop bar instead of an arrowhead. Amber is reserved for `telemetry`. |
| `edges[].stopAt` | Optional `'from'` or `'to'` on `blocked` edges, placing the stop bar at the control that enforces the block (`'from'` draws a T bar 3 units past the source control with no dot). Defaults to `'from'` when `from` is a `control` node and `to` is not, otherwise `'to'`. |
| `edges[].step` | Optional whole number starting at `1` for `attack` and `blocked` edges, or `false` on a `blocked` edge when a preceding `attack` edge already carries the step number. |

The build rejects unknown fields, `twoWay` edges, unknown IDs, and duplicate IDs with an error that names the problem. Every rendered diagram automatically includes a compact footer legend listing only the edge kinds, semantic node roles, and container kinds that appear in the spec.

### Step numbers

`attack` and `blocked` edges mark attack steps with a numbered circle in the risk color. On a labeled edge, the circle sits beside the start of the label text off the line. On an unlabeled edge, the circle sits on the line near the source node. In narrow layouts, step badges are placed in ascending vertical order.

An edge uses its `step` field when set. Otherwise it takes its 1-based position among all `attack` and `blocked` edges in the spec (unless `step: false` on a `blocked` edge). Setting `step` on any other edge kind fails the build.

## Place nodes on the grid

The grid works like CSS `grid-template-areas`:

- Each line is a row with space-separated cells.
- A `.` marks an empty cell.
- Repeat a node ID across a solid rectangle, such as `sentinel sentinel`, to span cells.
- Place every node in the grid.

All node columns share one width (`minNode` 136 in wide, 96 in narrow). Tiles fit their content (`minH` 64 wide, 56 narrow); a row equalizes to its tallest tile only when the difference is 20 units or less, otherwise shorter tiles center on the row midline so horizontal edges stay straight. Edges travel through cell gaps and empty cells without leaving the grid. An empty outer column in a narrow grid becomes a gutter lane placed midway between the nearest overlapping container border and the canvas edge; an empty cell left of a filled cell in a narrow grid adds an 18-unit side lane.

A zone wraps the cells of its listed nodes and must not cover an unlisted node. Two zones must stay separate or nest completely inside one another. Inner zones fit first so parent containers keep at least 8 units around nested subnets and every container stays at least 8 units inside the canvas edges.

The engine routes every edge automatically:

- Edges run straight between facing sides when the path is clear, aligning nearly straight ports (within 6 units) to eliminate jogs.
- Opposite edges between two tiles in the same row or column route as two parallel straight lines in wide layouts.
- Two or more unlabeled edges of the same kind leaving the same node share one bus trunk, with each tap entering its target's facing side at the target's center.
- Edges prefer the reading direction (left to right in wide layouts, top to bottom in narrow layouts) and penalize crossings and border hugging within 12 units; final corners on short narrow runs are rounded when the SVG path is drawn (`svg.mjs`).
- Container labels sit bottom right inside their container (8 units from the right and bottom borders). Edges route around them; in a one-column narrow container with a downward exit from a bottom-row node, the label wraps to two lines so the exit stays straight.

### Narrow layout

Narrow layouts are `360` units wide with `15.5px` labels and `15px` body, edge, container, and legend text, so text stays at least `14px` tall at the `350px` width `diagrams.test.mjs` checks. Below `480px`, `.g-diagram` bleeds `-1rem` into the side gutters while keeping captions and links aligned to the text column. In Chromium, the narrow drawing renders `360px` wide (`15px` text) at `390px`. Narrow legends align swatches on a 2-column grid with full-width entries placed after paired rows.

Without a `narrow` grid, the engine transposes `grid`. Narrow layouts fit two node columns well (plus an optional empty gutter column). Write an explicit `narrow` grid when transposition creates more columns or when edges need corridors. Both grids must place every node.

## Text limits

A label wraps to at most 3 lines (aim for 2), a sublabel to at most 2, and each item to at most 2. Labels are measured at regular weight (`400`). The engine balances lines and keeps a lone `/`, `&`, or dash with the preceding word. If a single word exceeds its box width or text exceeds its line limit, the build fails and reports the node, text, and available width. Shorten the text or span more grid columns.

Edge labels sit beside the longest clear straight segment, never on the line and never in a pill, keeping at least 12 units from foreign lines and container borders and at least 16 units from other edges' labels. Labels of 16 characters or fewer stay on one line in wide layouts; longer labels wrap to at most 2 lines in wide layouts. When space is tight, the engine widens surrounding gaps and recalculates. If a label or step number still does not fit after 20 passes, the build fails and names the edge.

Wide layouts target `820` units with `14.5px` regular node names and `13.5px` sublabels, edge labels, container labels, and legend text. Keep wide drawings to `877` units or less so they stay wide on a `768px` tablet; never `878` to `899` (uncovered between breakpoints) and never `995` or more (above the `52.5rem` floor). At `768px`, an `819`-unit wide drawing renders `13.5px` text at `12.2px` and an `877`-unit drawing renders it at `11.42px` (floor `11.4px`).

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
@container g-figure (max-width: 46.3rem) {
  .typography .g-diagram__art--wide:has(> svg:is([width^="83"], [width^="84"], [width^="85"], [width^="86"], [width^="87"])) { display: none; }
  .typography .g-diagram__art--wide:has(> svg:is([width^="83"], [width^="84"], [width^="85"], [width^="86"], [width^="87"])) + .g-diagram__art--narrow { display: block; }
}
```

Each SVG root carries `class="dg-root dg-wide"` or `class="dg-root dg-narrow"`, `role="img"`, `<title>`, and `<desc>`. Hiding the inactive wrapper with `display: none` removes the hidden SVG from the accessibility tree.

Inline `<style>` blocks apply page-wide, so all classes use the `dg-` prefix, narrow overrides scope under `.dg-narrow`, and each SVG emits only the CSS rules its own elements use to stay well under 20 KB. Element and marker IDs include the diagram name and layout, such as `dg-mcp07-solution-w-title` and `dg-attack-flow-w-s`, so multiple diagrams coexist on one page.

Every color uses a `--dg-*` CSS variable defined for `:root` and `.dark` in `docs/stylesheets/guide/tokens.css`, with a light fallback and a `prefers-color-scheme:dark` fallback block in the SVG for standalone viewing on GitHub. Stroke widths are `1px` for containers and tile hairlines, `1.4px` wide / `1.5px` narrow for regular edges, `1.75px` for attack/blocked edges, and `1.25px` dashed for attacker borders; corner radii are `3` for tiles, `14`/`12` for actors, `10` for containers (`6` for subnets), and `6` for orthogonal bends.

## Files

This directory contains the engine, specs, fixtures, and unit tests:

| File | Contents |
|---|---|
| `build.mjs` | CLI entry point, `renderDiagram`, and `renderAll` |
| `layout.mjs` | Spec parsing, step numbering, text measurement and wrapping, grid placement, container labels, beside-line edge labels, step badges, and footer legend |
| `route.mjs` | Orthogonal edge routing, port alignment, and bus trunks |
| `svg.mjs` | SVG rendering, per-diagram minimal CSS, and color variables |
| `specs/` | Published diagrams |
| `fixtures/` | Unpublished test diagrams |
| `diagrams.test.mjs` | Engine unit tests |
