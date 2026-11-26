# Diagram engine

`tools/diagrams` draws the guide's diagrams from specs written as data. Each spec in `specs/` becomes two SVG files in `docs/diagrams/`: `<name>.svg` for wide screens and `<name>.narrow.svg` for phones. Each spec also gets an entry in `docs/diagrams/manifest.json`. The engine is Node 22 ESM with no dependencies.

## Build, check, and test

```sh
node tools/diagrams/build.mjs             # write the SVG files and manifest.json
node tools/diagrams/build.mjs --check     # exit 1 if the committed files are out of date
node --test "tools/diagrams/*.test.mjs"   # run the tests
```

Commit the generated files together with the spec. The same specs always produce the same bytes, so `--check` fails only when a spec or the engine changed. It also fails when an SVG file has no spec. The build writes only `.svg` files and `manifest.json`.

## Write a spec

A spec is a module whose default export is plain data. The file name is the diagram name, in lowercase letters, digits, and hyphens. This is `specs/mcp07-solution.mjs`:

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
    { id: 'hr', label: 'MCP Server – HR' },
    { id: 'finance', label: 'MCP Server – Finance' },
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
| `title` | Short name of the diagram. It becomes the SVG `<title>` and the manifest title. |
| `description` | Text description of the diagram. It becomes the SVG `<desc>`. It may be empty. |
| `grid` | Where each node sits in the wide layout. See [Place nodes on the grid](#place-nodes-on-the-grid). |
| `narrow` | Optional grid for the narrow layout. Without it, the engine transposes `grid`. |
| `nodes[].id` | Name used in grids, zones, and edges. It starts with a letter. |
| `nodes[].label` | Title of the node, in bold. |
| `nodes[].sublabel` | Optional secondary text, a string or an array of strings. Each array entry starts a new line. |
| `nodes[].items` | Optional array of strings, drawn as a bulleted list. A node with items aligns its text left. |
| `nodes[].role` | How the node draws. The default is `component`. See [Roles](#roles). |
| `zones[].label` | Text on the zone's tab. |
| `zones[].nodes` | Ids of the nodes inside the zone. |
| `edges[].from`, `edges[].to` | Ids of the nodes the edge connects. The arrowhead points at `to`. |
| `edges[].label` | Optional text, drawn on a pill on the line. |
| `edges[].kind` | How the edge draws. The default is `flow`. See [Edge kinds](#edge-kinds). |
| `edges[].twoWay` | `true` draws an arrowhead at both ends. A blocked edge cannot be two-way. |
| `edges[].step` | Optional step number of an attack or blocked edge, a whole number from 1. See [Step numbers](#step-numbers). |

The build rejects unknown fields, unknown ids, and duplicate ids, and names the problem.

### Roles

| Role | Use it for | Drawing |
|---|---|---|
| `actor` | People, clients, and agents | Neutral box with large rounded corners |
| `attacker` | The attacker in an attack flow | Box with large rounded corners in the risk colour |
| `component` | Services and servers | Neutral box |
| `control` | Security controls, such as a gateway, an identity provider, or a firewall | Box in the accent colour |
| `data` | Stores, such as databases and vaults | Neutral box with a curved lid line |
| `boundary-note` | A short note about a boundary | Filled chip with no border |

### Edge kinds

| Kind | Use it for | Drawing |
|---|---|---|
| `flow` | Requests and data | Solid neutral line |
| `attack` | Steps an attacker takes | Solid line in the risk colour, with a step number |
| `blocked` | An attack step that a control stops, drawn from the attacker or attack step to the node where the control stops it | Dash-dot line in the risk colour, with a step number. It ends in a bar across the line, just short of the target, instead of an arrowhead. |
| `control` | A control acting, such as authorizing, validating, or blocking | Dashed line in the accent colour |
| `telemetry` | Logs and signals sent to monitoring | Dotted muted line |

Colour is never the only cue. Attack and blocked edges carry step numbers, a blocked edge ends in a stop bar, and control, telemetry, and blocked edges each have their own line pattern.

### Step numbers

Attack and blocked edges are the steps of an attack, and each one shows its step number in a filled circle in the risk colour. On an edge with a label, the circle sits at the start of the label pill. On an edge with no label, the circle sits on the line, as near the source as it fits. A text description can then refer to the number, as in "Step 2".

An edge's step number is its `step` field. Without one, the edge takes its position among the attack and blocked edges in the spec, counting from 1. Other edges do not count, and a `step` on any other kind of edge fails the build.

## Place nodes on the grid

The grid is a picture of the layout, in the style of CSS `grid-template-areas`:

- Each line is a row, and cells are separated by spaces.
- A `.` is an empty cell.
- To make a node span cells, repeat its id over a rectangle, such as `telem telem telem telem`.
- Every node appears in the grid once.

All node columns in a layout share one width, and every node in a row has the row's height. Edges run through the gaps between cells and through empty cells. They never leave the grid. A column or row with no nodes becomes a narrow corridor for edges, so add one when an edge has to go around a node.

A zone wraps the cells of its nodes. A zone must not cover a node that it does not list. Two zones must be apart, or one must sit completely inside the other.

The engine routes every edge itself:

- Edges run straight between facing sides when nothing is in the way.
- Unlabelled edges of one kind that leave the same side share a trunk that splits.
- Edges leave in the reading direction: left to right in the wide layout, top to bottom in the narrow layout.
- A straight vertical edge between nodes at least 200 units wide runs at three quarters of their shared width when it enters a zone through the zone's top edge. That leaves the top-left corner to the zone's tab.
- A zone's tab sits in its top-left corner. When an edge crosses that corner, the tab moves along the top edge or wraps to one more line. If neither fits, edges route around the tab.

### Narrow layout

Phones get the narrow layout, which is 360 units wide with 15 px text. That text draws at least 14 px tall when the file renders 350 px wide. Without a `narrow` grid, the engine transposes `grid`, so a row of five steps becomes a column of five. The narrow layout fits two node columns well. Write a `narrow` grid when the transposed grid has more columns than that, or when edges need corridors. Both grids must place every node.

## Text limits

A label wraps to at most 3 lines, a sublabel to at most 4, and each item to at most 2. Lines are balanced, and a lone `/`, `&`, or dash stays with the word before it. If a word is wider than its box, or text needs more lines than its limit, the build fails. The message names the node, the text, and the room it had. Shorten the text, or give the node more grid columns.

An edge label sits on its longest straight segment, clear of arrowheads and bends. When there is no room, the engine widens the gaps around it and lays out again. If a label still has no room after 16 passes, the build fails and names the label.

Wide layouts aim at a width of 800 units with 15 px labels and 14 px body text. In the guide's content column, about 680 px wide at a 1280 px viewport, an 800-unit file draws at 0.85 scale. A wide grid of five node columns with labelled edges grows to about 980 units and draws at 0.7 scale. Keep wide grids to four node columns when edges carry labels, or use two rows.

## How the hook uses the output

`docs/diagrams/manifest.json` lists every diagram as `{name: {title, description, wide: {width, height}, narrow: {width, height}}}`. The `<!-- guide:diagram NAME -->` marker inlines both files into one figure. Each file's root carries the class `dg-wide` or `dg-narrow`, so CSS can show one at a time:

```css
.dg-figure svg { display: block; max-width: 100%; height: auto; }
.dg-figure svg.dg-narrow { display: none; }
@media (max-width: 599px) {
  .dg-figure svg.dg-wide { display: none; }
  .dg-figure svg.dg-narrow { display: block; }
}
```

Each file has `role="img"`, a `<title>`, and a `<desc>`. The hidden file leaves the accessibility tree because of `display: none`.

The `<style>` block inside an inline SVG applies to the whole page. All class names start with `dg-`, and every file carries the same rules, so many diagrams can share a page. Ids include the diagram name and the layout, such as `dg-mcp07-solution-w-title` and `dg-mcp07-solution-n-title`. Marker ids follow the same rule, so each layout has its own arrowhead and stop-bar markers, such as `dg-attack-flow-w-stop`.

Every colour is a CSS variable with a fallback, such as `var(--dg-fg, #1f2328)`. A `prefers-color-scheme: dark` block inside the file swaps the fallbacks, so the file also works as a plain image on GitHub. On the site, set the variables for the light and dark schemes from the guide's tokens. With token values close to the shadcn defaults, this mapping passes WCAG AA for text and 3:1 for lines and borders in both modes. Check it again against the final tokens.

| Variable | Draws | Suggested value |
|---|---|---|
| `--dg-font` | All text | The page font stack |
| `--dg-fg` | Labels and edge label text | `var(--guide-fg)` |
| `--dg-muted` | Secondary text, tab text, telemetry edges | `var(--guide-muted)` |
| `--dg-line` | Node borders and flow edges | `color-mix(in srgb, var(--guide-fg) 52%, var(--guide-bg))` |
| `--dg-surface` | Node fill | `var(--guide-bg)` |
| `--dg-chip` | Zone tabs, flow and telemetry label pills, boundary notes | `var(--guide-surface)` |
| `--dg-zone` | Zone fill | `color-mix(in srgb, var(--guide-surface) 55%, var(--guide-bg))` |
| `--dg-zone-line` | Zone border | `color-mix(in srgb, var(--guide-fg) 45%, var(--guide-bg))` |
| `--dg-accent` | Control nodes and control edges | `var(--guide-accent)` |
| `--dg-accent-surface` | Control node fill and control label pills | `color-mix(in srgb, var(--guide-accent) 11%, var(--guide-bg))` |
| `--dg-risk` | Attacker nodes, attack and blocked edges, and stop bars | `var(--guide-risk)` |
| `--dg-risk-surface` | Attacker node fill, and attack and blocked label pills | `var(--guide-risk-surface)` |
| `--dg-risk-strong` | Step number circles | Light: `var(--guide-risk)`. Dark: a deeper red that keeps 4.5:1 with white, such as `#da3633`, because a dark-mode risk colour is too light for a white numeral. |
| `--dg-on-risk` | Step numerals | `#ffffff` |

## Files

| File | Contents |
|---|---|
| `build.mjs` | Command line, `renderDiagram`, and `renderAll` |
| `layout.mjs` | Spec parsing, step numbers, text measurement and wrapping, grid placement, tabs, label pills, and step number placement |
| `route.mjs` | Edge routing |
| `svg.mjs` | SVG output and the colour variables |
| `specs/` | Published diagrams |
| `fixtures/` | Test diagrams that are not published |
| `diagrams.test.mjs` | Tests |
