# Diagram engine

`tools/diagrams` generates the guide's diagrams from data specs in `specs/`. Each spec produces two SVG files in `docs/diagrams/`: `<name>.svg` for wide screens and `<name>.narrow.svg` for phones, plus an entry in `docs/diagrams/manifest.json`. The engine runs on Node 22 ESM with zero dependencies.

For strokes, corner radii, palette token mappings, and visual conventions, read the [diagram style guide](../../CONTRIBUTING.md#diagrams-and-the-diagram-style-guide).

## Build, check, and test

```sh
node tools/diagrams/build.mjs             # write the SVG files and manifest.json
node tools/diagrams/build.mjs --check     # exit 1 if the committed files are out of date
node --test "tools/diagrams/*.test.mjs"   # run the tests
```

Commit the generated SVGs and `manifest.json` together with the spec. Because output is deterministic, `--check` fails only when a spec or the engine changed, or when an SVG file has no matching spec. The build writes only `.svg` files and `manifest.json`.

## Write a spec

A spec is an ES module whose default export is plain data. Name the file with lowercase letters, digits, and hyphens. This example shows `specs/mcp07-solution.mjs`:

```js
export default {
  title: 'Token audience validation at the MCP gateway',
  description: '',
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
    { id: 'client', label: 'Client / Agent', role: 'actor' },
    { id: 'entra', label: 'Entra ID', sublabel: 'Identity Provider', role: 'control' },
    { id: 'apim', label: 'API Management (MCP Gateway)', role: 'control' },
    { id: 'hr', label: 'MCP Server - HR' },
    { id: 'finance', label: 'MCP Server - Finance' },
  ],
  zones: [{ label: 'Private Network', nodes: ['hr', 'finance'] }],
  edges: [
    { from: 'client', to: 'entra', label: 'Request token for HR' },
    { from: 'entra', to: 'client', label: 'JWT (aud=HR)' },
    { from: 'client', to: 'apim', label: 'API call with HR token' },
    { from: 'apim', to: 'hr', label: 'aud validated' },
    { from: 'apim', to: 'finance', label: 'aud mismatch', kind: 'control' },
  ],
};
```

| Field | Meaning |
|---|---|
| `title` | Short diagram title. Becomes the SVG `<title>` and the manifest title. |
| `description` | Full-sentence text description. Becomes the SVG `<desc>`. Published diagrams must not leave this empty. |
| `grid` | Node layout for wide screens. See [Place nodes on the grid](#place-nodes-on-the-grid). |
| `narrow` | Optional grid for narrow screens. Without it, the engine transposes `grid`. |
| `nodes[].id` | Identifier used in grids, zones, and edges. Must start with a letter. |
| `nodes[].label` | Bold title of the node. |
| `nodes[].sublabel` | Optional secondary text as a string or array of strings. Each array item starts a new line. |
| `nodes[].items` | Optional array of strings drawn as a bulleted list with left-aligned text. |
| `nodes[].role` | Visual role of the node (`actor`, `attacker`, `component`, `control`, `data`, or `boundary-note`). Defaults to `component`. |
| `zones[].label` | Text on the zone tab. |
| `zones[].nodes` | Node IDs enclosed by the zone. |
| `edges[].from`, `edges[].to` | Connected node IDs. The arrowhead points to `to`. |
| `edges[].label` | Optional text drawn in a pill on the line. |
| `edges[].kind` | Edge kind (`flow`, `attack`, `blocked`, `control`, or `telemetry`). Defaults to `flow`. |
| `edges[].twoWay` | Set to `true` to draw arrowheads at both ends. A `blocked` edge cannot be two-way. |
| `edges[].step` | Optional step number (whole number starting at 1) for `attack` and `blocked` edges. |

The build rejects unknown fields, unknown IDs, and duplicate IDs with an error naming the problem.

### Step numbers

`attack` and `blocked` edges mark attack steps with a numbered circle in the risk color. On a labeled edge, the circle sits at the start of the label pill. On an unlabeled edge, it sits on the line near the source node.

An edge uses its `step` field when set. Otherwise it takes its 1-based position among all `attack` and `blocked` edges in the spec. Setting `step` on any other edge kind fails the build.

## Place nodes on the grid

The grid works like CSS `grid-template-areas`:

- Each line is a row with space-separated cells.
- A `.` marks an empty cell.
- Repeat a node ID across a rectangle (such as `telem telem telem telem`) to span cells.
- Place every node in the grid once.

All node columns share one width, and all nodes in a row share one height. Edges travel through cell gaps and empty cells without leaving the grid. An empty row or column becomes a narrow routing corridor, so add one when an edge needs space to go around a node.

A zone wraps the cells of its listed nodes and must not cover an unlisted node. Two zones must either stay separate or nest completely inside one another.

The engine routes every edge automatically:

- Edges run straight between facing sides when the path is clear.
- Unlabeled edges of the same kind leaving the same side share a trunk before splitting.
- Edges exit in the reading direction: left to right in wide layouts, top to bottom in narrow layouts.
- A straight vertical edge between nodes at least 200 units wide enters a zone top edge at three quarters of their shared width, keeping the top-left corner clear for the zone tab.
- A zone tab sits in the top-left corner. If an edge crosses that corner, the tab shifts along the top edge or wraps to another line. If neither fits, edges route around the tab.

### Narrow layout

Phones use the narrow layout (`360` units wide with `15px` text, keeping rendered text at least `14px` tall at a `390px` viewport). Without a `narrow` grid, the engine transposes `grid`. Narrow layouts fit two node columns well; write an explicit `narrow` grid when transposition creates more columns or when edges need corridors. Both grids must place every node.

## Text limits

A label wraps to at most 3 lines, a sublabel to at most 4, and each item to at most 2. The engine balances lines and keeps a lone `/`, `&`, or hyphen with the preceding word. If a single word exceeds its box width or text exceeds its line limit, the build fails and reports the node, text, and available width. Shorten the text or span more grid columns.

Edge labels sit on the longest straight segment, clear of arrowheads and bends. When space is tight, the engine widens surrounding gaps and recalculates. If a label still does not fit after 16 passes, the build fails and names the label.

Wide layouts target `800` units (`15px` labels, `14px` body text), which draws at 0.85 scale in the guide's `680px` content column at a `1280px` viewport. A five-column wide grid with labeled edges grows to about `980` units (0.7 scale). Keep wide grids with labeled edges to four columns or split them across two rows.

## How the hook uses the output

`docs/diagrams/manifest.json` maps each diagram name to `{title, description, wide: {width, height}, narrow: {width, height}}`. The `<!-- guide:diagram NAME -->` marker inlines both SVGs into one `<figure>`. Each SVG root carries `dg-wide` or `dg-narrow` so CSS displays one at a time:

```css
.dg-figure svg { display: block; max-width: 100%; height: auto; }
.dg-figure svg.dg-narrow { display: none; }
@media (max-width: 599px) {
  .dg-figure svg.dg-wide { display: none; }
  .dg-figure svg.dg-narrow { display: block; }
}
```

Each SVG carries `role="img"`, `<title>`, and `<desc>`. Hiding the inactive SVG with `display: none` removes it from the accessibility tree.

Inline `<style>` blocks apply page-wide, so all classes use the `dg-` prefix and share identical rules. Element and marker IDs include the diagram name and layout (such as `dg-mcp07-solution-w-title` and `dg-attack-flow-w-stop`) so multiple diagrams coexist safely on one page.

Every color uses a `--dg-*` CSS variable with a light fallback and a `prefers-color-scheme: dark` fallback block for standalone viewing on GitHub. See [CONTRIBUTING.md](../../CONTRIBUTING.md#diagram-palette-token-mapping) for the full variable-to-token table.

## Files

| File | Contents |
|---|---|
| `build.mjs` | CLI entry point, `renderDiagram`, and `renderAll` |
| `layout.mjs` | Spec parsing, step numbering, text measurement and wrapping, grid placement, tabs, label pills, and step badges |
| `route.mjs` | Edge routing |
| `svg.mjs` | SVG rendering and color variables |
| `specs/` | Published diagrams |
| `fixtures/` | Unpublished test diagrams |
| `diagrams.test.mjs` | Engine unit tests |
