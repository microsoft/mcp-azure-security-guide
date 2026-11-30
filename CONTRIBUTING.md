# Contributing to the MCP Azure Security Guide

Use this guide to build the site locally, edit shared data and pages, generate diagrams, run the verification checks, and manage releases and theme upgrades.

## What lives where

Prose, structured facts, templates, diagrams, and checks live in separate folders:

| Folder | Purpose |
|---|---|
| `docs/` | Markdown pages, stylesheets (`stylesheets/guide/`), client script (`javascripts/guide.js`), images, and generated diagram SVGs (`diagrams/`). |
| `docs/data/` | Shared YAML files for risk metadata, Azure services and capabilities, OWASP frameworks, incidents, Sherpa camps, adoption steps, and moved anchors. |
| `hooks/` | ProperDocs hook adapter (`guide.py`) and pure-Python modules (`guide_lib/`) that validate data, expand tokens and markers, decorate HTML, and adjust the search index. |
| `icons/` | 35 vendored Material Design Icons SVGs for page and risk banners, reader path cards, page tools, and the specification bar, plus their Pictogrammers `LICENSE`. |
| `overrides/` | `mkdocs-shadcn` template overrides (`templates/`), ProperDocs' `sitemap.xml` override, guide page partials (`partials/`), and hook-rendered Jinja partials (`partials/guide/`). |
| `schema/` | JSON Schema Draft 2020-12 files that validate `docs/data/` files and page front matter. |
| `tools/diagrams/` | Zero-dependency Node 22 ESM diagram engine (`build.mjs`, `layout.mjs`, `route.mjs`, `svg.mjs`), specs (`specs/`), fixtures, and tests. |
| `tools/verify/` | Static verification scripts, the `run_all.py` runner, verification Python requirements, and the Node Kusto syntax checker (`kusto/`). |
| `tests/` | Pre-rehaul baseline files and approved sentence removals (`baseline/`), hook unit tests (`hook/`), and Playwright browser tests and visual baselines (`e2e/`). |
| `skills/` | Agent skills shipped in this repository, including `mcp-implementation-security-review/`. |
| `.github/workflows/` | GitHub Actions workflows for CI, GitHub Pages deployment, weekly external link checks, and manual rollback. |

## Set up and preview

Install these tools before you start:

- **Python 3.12** to build the site and run verification scripts.
- **Node 22** to build diagrams, check Kusto queries, and run Lighthouse.
- **Bicep CLI (`bicep`) or Azure CLI (`az` with `az bicep`)** on `PATH` so `tools/verify/check_snippets.py` compiles Bicep blocks. Without either CLI, `check_snippets.py` skips Bicep blocks instead of compiling them.
- **Docker** to run the Playwright container (`tests/e2e/container.py`) for visual baseline checks.

If your network reaches PyPI only through a mirror, export `PIP_INDEX_URL` in your shell before you run `tests/e2e/container.py`. The script forwards `PIP_INDEX_URL`, `PIP_EXTRA_INDEX_URL`, `PIP_TRUSTED_HOST`, `HTTP_PROXY`, `HTTPS_PROXY`, and `NO_PROXY` into the container.

1. Create and activate a Python 3.12 virtual environment:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   On Windows PowerShell:

   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. Install the pinned documentation build dependencies:

   ```bash
   pip install -r requirements-docs.txt
   ```

   ProperDocs builds the site from `properdocs.yml` with `mkdocs-shadcn==0.13.0`. Nothing runs `mkdocs`. `mkdocs==1.6.1` stays in `requirements-docs.txt` only because `mkdocs-shadcn` and `mkdocs-redirects` require it.

3. Preview the site with live reload, or run a strict static build:

   ```bash
   python -m properdocs serve
   python -m properdocs build --strict
   ```

4. Install the verification dependencies to run static checks and the Kusto syntax checker:

   ```bash
   pip install -r tools/verify/requirements.txt
   npm ci --prefix tools/verify/kusto
   ```

5. If you change CSS, templates, `guide.js`, or layout, install the browser and Lighthouse test dependencies:

   ```bash
   npm ci --prefix tests/e2e
   python -m playwright install chromium webkit
   ```

## Facts live in data files

Each shared fact lives in one YAML file under `docs/data/`. The hook loads every file in `on_config`, validates it against its schema in `schema/`, checks all cross-references, and fails the build on any mismatch.

| Data file | Schema | Contents |
|---|---|---|
| `docs/data/risks.yml` | `schema/risks.schema.json` | OWASP edition, reviewed `spec_version`, `coverage_levels`, and all 10 `risks` entries (`id`, `owasp_id`, `title`, `page`, `icon`, `coverage`, `summary`, `services`, `related`, `crosswalk`, `crosswalk_rationale`, `incidents`, `legacy_coverage_slug`, optional `also_known_as`). |
| `docs/data/azure_services.yml` | `schema/azure_services.schema.json` | Status labels (`statuses`), Azure `services` (`id`, `name`, `short`, `url`, `category`, optional `aliases`), and `capabilities`. |
| `docs/data/frameworks.yml` | `schema/frameworks.schema.json` | Crosswalked OWASP frameworks (`llm2025`, `llm2026`, `asi2026`) and their item IDs, names, and URLs. |
| `docs/data/incidents.yml` | `schema/incidents.schema.json` | Disclosed incidents and research demonstrations (`id`, `title`, `date`, `kind`, `evidence`, `summary`, `risks`, optional `controls`, `sources`). |
| `docs/data/sherpa.yml` | `schema/sherpa.schema.json` | Sherpa `repo_url`, `site_url`, top-level `protocol_note`, and `camps` with `covers` (`risk` and `lab` boolean). The hook derives each risk's camps from this file. |
| `docs/data/journey.yml` | `schema/journey.schema.json` | Ordered `adoption` journey steps and Start here `reader_paths` (`id`, `label`, `question`, `steps`, `end`, optional `icon`). |
| `docs/data/moved_anchors.yml` | `schema/moved_anchors.schema.json` | Optional map of `old_page.md#old-anchor: new_page.md#new-anchor` for sections that moved across pages. |

### Add an Azure service capability

Never type a capability release status by hand in Markdown prose. Add the capability to `capabilities` in `docs/data/azure_services.yml` and reference it with `[[cap:ID]]` or `[[status:ID]]`:

```yaml
- id: container-apps-traffic-splitting
  service: container-apps
  name: "Multiple-revision traffic splitting"
  status: ga
  checked: 2026-11-26
  source: https://learn.microsoft.com/en-us/azure/container-apps/traffic-splitting
  note: "Traffic splitting requires multiple revision mode with combined traffic weights totaling 100%. Deployment labels remain in preview."
```

Capability fields follow these rules:

- `id` is a lowercase hyphenated slug, unique across `capabilities`.
- `service` must match an existing `id` in `services`.
- `status` must be one of `ga` (Generally available), `preview` (Preview), `unverified` (Not yet verified), or `unavailable` (Not available).
- `checked` is the ISO 8601 date (`YYYY-MM-DD`) when you verified the status against `source`.
- `source` is an `https://` primary documentation URL.
- `note` is optional. When you include it, the hover card of the capability's status badge shows the note, a small `i` in the badge marks it, and `[[capnote:ID]]` outputs the note as escaped plain text.

## Page front matter

During `on_nav`, the hook validates every Markdown page's front matter against `schema/page.schema.json`. Risk pages set `risk:` and cannot also set `summary`, `icon`, `journey`, or `hero`. Every other page requires `summary`. Adoption pages and split adoption subpages set `journey:`.

| Key | Type | Purpose |
|---|---|---|
| `summary` | string | Required on non-risk pages. Shown in the page banner, cards, and HTML meta description. Forbidden on risk pages. |
| `eyebrow` | string | Banner eyebrow label. Defaults to the page's navigation section title. |
| `icon` | string | Vendored Material Design Icons SVG name in `icons/` without prefix or `.svg`, such as `shield-lock`, for the banner icon tile. Forbidden on risk pages. |
| `risk` | string | Risk ID (`MCP01` through `MCP10`) from `docs/data/risks.yml`. Must match the risk's `page` path. |
| `journey` | string | Adoption step ID from `docs/data/journey.yml` (`when`, `migrate`, `build`, `deploy`, `operate`, `govern`). Forbidden on risk pages. |
| `hero` | object | Home page hero configuration (`title`, `promise`, `primary: {label, page}`, optional `secondary: {label, page}`). Forbidden on risk pages. |
| `hide` | array | Page parts to hide. Templates read `navigation` (sidebar and column), `toc` (table of contents and column), and `feedback` (feedback prompt). The schema also accepts `footer`, `path`, `tags`, and `edit`. |
| `title` | string | Optional page title override for navigation and page metadata. |
| `description` | string | Optional meta description override. Defaults to `summary`, or to the risk summary on risk pages. |
| `template` | string | Optional Jinja template override supported by ProperDocs. |
| `search` | object | Optional `boost` (number) or `exclude` (boolean) settings. `hooks/guide_lib/search.py` applies them after build. |
| `sitemap` | boolean | Set to `false` to exclude the page from `sitemap.xml` (`overrides/sitemap.xml`). |
| `glightbox` | boolean | Set to `false` to disable the image lightbox on the page. |

`schema/page.schema.json` also permits unused legacy keys (`subtitle`, `status`, and `tags`) that `mkdocs-shadcn` does not render.

## Tokens and markers

During `on_page_markdown`, the hook skips fenced code blocks and inline code spans, then expands inline tokens and block markers.

### Inline tokens

| Token | Example | Renders |
|---|---|---|
| `[[cap:ID]]` | `[[cap:entra-obo]]` | Inline capability phrase with a muted service link, the capability name linking to `source`, and a soft status badge. The badge opens a hover card with the `checked` date, a link to `source`, and the `note`. |
| `[[capnote:ID]]` | `[[capnote:entra-obo]]` | The capability's `note` as escaped plain text, for table notes columns. |
| `[[status:ID]]` | `[[status:entra-obo]]` | The capability's status pill for table status cells, with the same hover card as `[[cap:ID]]`. |
| `[[svc:ID]]` | `[[svc:apim]]` | Plain underlined link (`ref.html`) to the service's Microsoft Learn URL. |
| `[[risk:ID]]` | `[[risk:MCP03]]` | Plain underlined link (`ref.html`) to the risk page with its ID and title. |

Chips stay inside structured components such as banners, cards, and guide tables, not in running text. Write a comma between `[[svc:]]`, `[[risk:]]`, or `[[cap:]]` tokens in a row.

### Hover cards and abbreviations

Write `[trigger]^[card text]` to explain a term in its sentence. The trigger shows a dotted underline, and its card opens on hover, keyboard focus, or a tap. Keep the trigger to one to three words, because it does not wrap across lines. Keep the card text to one or two short sentences without square brackets. The hook turns each one into the guide's hover card (`overrides/partials/guide/hovercard.html`), the same card that status badges open. The trigger, its card, and any closing punctuation right after it stay on one line.

Each abbreviation in `docs/includes/abbreviations.md` gets that card, with its expansion, at its first use on a page. A use in a paragraph, list item, table cell, or heading that also spells out the term, as in `Proof Key for Code Exchange (PKCE)`, counts as the first use and gets no card. Uses in headings and links, and later uses, stay plain text. A tap on a link must follow it, so a term first used in link text, such as in a capability name, passes its card to the next use outside a link. When the page has no such use, the status card right after the link spells the term out; with no status card there, the build fails.

### Block markers

Place each block marker alone on its own line. Indentation is preserved so markers work inside admonitions.

| Marker | Example | Renders |
|---|---|---|
| `<!-- guide:hero -->` | `<!-- guide:hero -->` | Home page hero section from front matter `hero:`. |
| `<!-- guide:path-cards -->` | `<!-- guide:path-cards -->` | Reader role cards from `journey.yml` that link to `start/#<path-id>`. Each card shows the path's icon on a screen panel, the role label, and the role's question. |
| `<!-- guide:risk-grid -->` | `<!-- guide:risk-grid -->` | Risk cards grid from `risks.yml`. Each card shows the risk's icon on a screen panel, the title, and the one-line `summary`. The footer has the risk ID and the coverage label beside a colored dot. |
| `<!-- guide:risk-matrix -->` | `<!-- guide:risk-matrix -->` | Table of all 10 risks, coverage badges, services, primary crosswalk IDs, and Sherpa camps. |
| `<!-- guide:coverage-legend -->` | `<!-- guide:coverage-legend -->` | Coverage level badges and definitions from `risks.yml`. |
| `<!-- guide:service-catalog -->` | `<!-- guide:service-catalog -->` | Services grouped by category with covering risk chips, guide page links on a separate line, and capability badges. |
| `<!-- guide:crosswalk -->` | `<!-- guide:crosswalk -->` | Full OWASP crosswalk table with primary and secondary mappings and rationale. |
| `<!-- guide:incidents -->` | `<!-- guide:incidents -->` | Incident cards with date, kind, evidence level, a separate row of risk chips, a list of Azure mitigations, and sources. |
| `<!-- guide:camp-map -->` | `<!-- guide:camp-map -->` | Table mapping Sherpa camps to lab-covered and mentioned risks, plus the protocol note. |
| `<!-- guide:journey -->` | `<!-- guide:journey -->` | Full-width adoption journey stepper. Marks the current step and shows a progress bar when `journey:` front matter is set. |
| `<!-- guide:reader-paths -->` | `<!-- guide:reader-paths -->` | Content tabs for each reader path with ordered steps and computed reading times. |
| `<!-- guide:hands-on -->` | `<!-- guide:hands-on -->` | Sherpa camp callout on a risk page (`full`, `partial`, or `none` state). |
| `<!-- guide:next-steps -->` | `<!-- guide:next-steps -->` | Related risk chips and crosswalk ids on a risk page. It leaves out the risks the pager under the page already links. The row labels link to the risk matrix on the MCP hub and to the crosswalk page. |
| `<!-- guide:seen-in-production -->` | `<!-- guide:seen-in-production -->` | Links from a risk scenario admonition to matching anchors on `docs/mcp/incidents.md`. |
| `<!-- guide:diagram NAME -->` | `<!-- guide:diagram mcp07-solution -->` | Figure with inline wide and narrow SVGs, caption, collapsible text description, and standalone SVG link. |

The hook also passes through `<!-- guide:stub -->` so draft builds succeed, but `tools/verify/check_conformance.py` fails when any page still contains it.

### Build failures enforced by the hook

`properdocs build --strict` fails if the hook encounters any of these conditions:

- Invalid YAML, schema violations, duplicate IDs, broken cross-references, missing pages, or icons missing from `icons/` in `docs/data/*.yml` or front matter.
- An unknown token kind, an unknown ID in any token, or `[[capnote:ID]]` for a capability without a `note`.
- Service, risk, or capability tokens in a row with only spaces between them (`hooks/guide_lib/source.py`). Write a comma between references in a row.
- A token inside an ATX Markdown heading (`#` through `######`, enforced in `hooks/guide_lib/source.py`), or a token whose placeholder Markdown drops or duplicates, such as inside an abbreviation definition (`fill` in `hooks/guide_lib/decorate.py`). Tokens render cleanly in plain text, lists, tables, admonitions, blockquotes, bold text, content tabs, footnotes, and definition lists. A token inside link text, image alt text, an HTML `title` attribute, or a link-reference title builds without error but renders broken HTML.
- A hover card in the theme's block form (`[trigger]^[#id]` with a `/// hover-card` block), which opens on hover only, or one whose card holds nested markup (`hover_cards` in `hooks/guide_lib/decorate.py`).
- A `<!-- guide:... -->` comment that is not alone on its line, an unknown marker name, or an argument on a marker other than `diagram`.
- Zero or more than one page containing `<!-- guide:reader-paths -->`, `<!-- guide:risk-matrix -->`, `<!-- guide:crosswalk -->`, or `<!-- guide:incidents -->`. Link generation (`Site.page_with` in `hooks/guide_lib/context.py`) requires each of those markers on exactly one page.
- Risk-only markers (`hands-on`, `next-steps`, `seen-in-production`) on a page without `risk:` front matter, `seen-in-production` on a risk with no incidents, or `hero` without `hero:` front matter.
- A diagram missing from `docs/diagrams/manifest.json`, missing its `.svg` or `.narrow.svg` file, or carrying an empty `description`.
- A content SVG referenced in an `<img>` tag without explicit `width` and `height` attributes when its root `<svg>` element lacks both a `viewBox` and pixel `width` and `height` attributes (`image_size` in `hooks/guide_lib/decorate.py`).
- A page with front matter and no `# H1` heading, a risk page that duplicates its `legacy_coverage_slug` ID, or a page that still has an anchor moved away in `docs/data/moved_anchors.yml`.

## Components

The components reference page lives at [docs/reference/components.md](docs/reference/components.md) and builds to `/reference/components/`. It stays out of `properdocs.yml` navigation and sets `search: {exclude: true}`. Because `overrides/sitemap.xml` omits pages with `search: {exclude: true}`, the page is also excluded from `sitemap.xml`. Open it during local previews to inspect badges, inline references, hover cards, risk cards, admonitions, and tables on one page when you edit CSS or upgrade the theme.

## Theme, stylesheets, icons, and search

ProperDocs (`properdocs==1.6.7`) builds the site with `mkdocs-shadcn==0.13.0`, pinned in `requirements-docs.txt`. In `properdocs.yml`, `hide_source_files: true` stops the build from publishing raw Markdown files with unexpanded `[[...]]` tokens next to HTML. `overrides/templates/page.html` omits the theme's raw-Markdown copy button either way. The guide's **Copy page as Markdown** button copies the rendered page instead. `show_stargazers: false` stops visitor browsers from calling `api.github.com`.

### Template overrides

Custom templates live under `overrides/`:

- `overrides/templates/` holds 15 `mkdocs-shadcn` overrides (13 in `overrides/templates/` and 2 in `overrides/templates/partials/`). They add head metadata, the skip link, the specification bar, header tabs with `aria-current`, phone search, and `?q=` links. They keep `div#toc` with `role="navigation"` for the table of contents. The sidebar lists each section's index page first without blurred fades. The phone menu (`bottom_sidebar.html`) shows each section as a muted label with its pages below. Like the desktop sidebar, it lists the index page first. `guide.js` sets `--g-menu-top` to open the phone menu under the header. On the home page, `page.html` omits the header row and date. Other pages show one UTC `Last update` date (`datetime.html`). Every page but the home page ends with the pager (`bottom_navigation.html`): a quiet link to the previous page and a card for the next page with its summary. The home page's hero and path cards already lead on. Then comes a footer that has no theme credit (`footer.html`, which includes `partials/copyright.html`). The home page leaves out the footer's author credit, because its Contributors section names the authors.
- `overrides/partials/` holds 4 guide partials (`actions.html`, `copyright.html`, `feedback.html`, and `specbar.html`) that those templates include. `actions.html` shows the **Copy page as Markdown** label from 768 px and only its icon on phones. The specification bar runs from navy to light pink. `tokens.css` names its stops (`--guide-specbar-*`), and `components-b.css` moves them with the items each width shows, so the white text stays on the navy-to-orchid run. `components-b.css` also styles the pager (`.g-pager`), whose row `base.css` sizes, and the home page's contributors list (`a.g-github`).
- `overrides/partials/guide/` holds the Jinja partials that `hooks/guide.py` renders for tokens (including `ref.html` for inline links) and block markers.
- `overrides/sitemap.xml` overrides ProperDocs' sitemap template to drop pages with `sitemap: false` or `search: {exclude: true}`.

### Stylesheets

Guide styles live under `docs/stylesheets/guide/` and load in this `extra_css` order in `properdocs.yml`:

| File | Owns |
|---|---|
| `tokens.css` | Design tokens. Neutrals, fonts, radii, and warning accents (`--warning`) map to `mkdocs-shadcn` CSS variables. Risk, coverage, status, code, other admonition, banner, and diagram colors, plus icon mask data URIs, live here. The `--guide-screen-*` tokens define the screen panel of a home page card and the glow behind the icon. Light mode uses a pale panel with an indigo dot grid, and dark mode uses a near-black panel with faint scanlines. |
| `base.css` | Focus rings (inset on the search row), one page column for every block and the bottom navigation (`--g-measure`, 47.5rem, or 56rem on the home page), no bottom margin under a page's last block, empty-column collapse, page header and date, skip link, header and its tabs (semibold open tab, no pill), search dialog, sidebar (no fades). Typography (`#summary` reset, dark-mode raster dimming, disabled code ligatures), code blocks and Pygments syntax colors, Markdown tables (header labels centered vertically, one-line first-column code IDs, scroll cue), admonitions and collapsible blocks as one card (an equal 1px edge on all four sides, a tint, and a bold title; full-height code when open), content tabs (pills on phones), task lists, and reduced-motion rules. |
| `components-a.css` | Page banner, home hero, path and risk cards, component chips, hover cards and their triggers, status badges (soft style in running text), inline capabilities, and coverage legend. Path and risk cards share 12 px corners, a screen panel, a border and glow on hover or keyboard focus, and a slight press. |
| `components-b.css` | Single-line specification bar (drops items below 864 px and 640 px; its orchid eases into the pink end behind the dismiss button), guide tables (header labels centered vertically, top-aligned body cells) and status cells, full-width adoption journey stepper, incident cards (theme list indent on mitigations, catalog-size risk chips), Azure service catalog, Sherpa hands-on callout, next steps (muted labels that link the risk matrix and the crosswalk, underlined on hover or focus), seen-in-production strip, diagrams and their phone bleed (on a tablet only a drawing of 830 to 879 units bleeds, while the column is too narrow for it), footer, and feedback form. |
| `print.css` | Print rules that switch paper to the light palette, expand all content tabs, hide site chrome, and append external link URLs. |

### Icons

`icons/` holds 35 vendored Material Design Icons SVGs and their Pictogrammers Apache 2.0 license in `icons/LICENSE`. Local SVGs let the build run without Iconify calls. The header logo and favicon live at `docs/assets/images/shield-check.svg` so the theme inlines a local SVG.

`docs/assets/images/azure.svg` is the unmodified `10018-icon-service-Azure-A.svg` from Microsoft's Azure Public Service Icons V25, used in the home hero tile. Microsoft permits it in documentation, and it must not be recolored, cropped, flipped, rotated, or reshaped, so never optimize or edit the file. It may represent only Azure, and the hero's promise line names Microsoft Azure near it.

To add a new icon:

1. Save the Material Design Icons SVG to `icons/<name>.svg` with its lowercase hyphenated name and no prefix.
2. Reference `<name>` in page front matter `icon:` or `docs/data/*.yml`.
3. Run `python -m properdocs build --strict`.
4. Commit the SVG with the page or data change.

### Search exclusion and weighting

ProperDocs' built-in `search` plugin indexes every page and element with equal weight. `hooks/guide_lib/search.py` adjusts the index after each build:

1. During `on_page_context`, `SearchPlan` records `search: {exclude: true}` pages, `search: {boost: <number>}` values, and cleaned HTML. It drops heading permalink links (`a.headerlink`), `data-search-exclude` elements (including the banner eyebrow and risk metadata in `overrides/partials/guide/banner.html`), and inline tags outside code blocks. Dropping inline tags keeps punctuation next to linked words in snippets.
2. During `on_post_build`, `SearchPlan.apply` rewrites `search/search_index.json` to drop excluded pages and reindex pages from that cleaned HTML. It sets each whole-page `boost` to twice the page boost and each section `boost` to the page boost.
3. `SearchPlan.apply` patches `search/worker.js` so Lunr weights `title` fields by `10` and applies each entry's `boost` to added documents.

For shared `?q=` links, `overrides/templates/search.html` sets the search input ID to `#properdocs-search-query` for ProperDocs' `search/main.js`. That input stops `keyup` propagation so `main.js` does not race the theme's 300 ms debounced search. `docs/javascripts/guide.js` opens the search dialog on load.

## Page templates

### Risk pages

Start every risk page with `# MCPNN: <Exact OWASP Title>`. The hook renders that heading inside the banner. Follow it with these 9 `##` sections in exact order, which `tools/verify/check_conformance.py` checks:

1. `## Key takeaways` (4 to 6 factual bullets)
2. `## Real-world scenario` (`!!! attack` admonition, ending with `<!-- guide:seen-in-production -->` when the risk has incidents)
3. `## Understanding the risk` (keeps slug `#understanding-the-risk`)
4. `## The Azure solution` (keeps slug `#the-azure-solution`, includes the control table, solution diagram, and `### Network security`)
5. `## Implement` (checked snippets in content tabs)
6. `## Detect and respond` (Kusto detection queries and containment steps)
7. `## Review checklist` (task list mirroring `skills/mcp-implementation-security-review/SKILL.md`)
8. `## Try it hands-on` (`<!-- guide:hands-on -->`)
9. `## See also {#next-steps}` (`<!-- guide:next-steps -->`, keeps slug `#next-steps`)

Every section must contain content.

### Adoption pages

Set `journey: <step>` in front matter and place `<!-- guide:journey -->` at the top of the page. Include platform options as `[[cap:]]` references and platform limits in `!!! warning` admonitions. Call out specification changes in `!!! spec "Changed in 2026-07-28"` admonitions linked to `docs/whats-new.md`, and close with a checklist and related `[[risk:]]` links.

Keep every adoption page at or under 300 lines. When a page grows past 300 lines, move the section to a subpage with the parent's `journey:` value in front matter, and leave a summary section on the parent page whose heading keeps the original slug.

## Diagrams and the diagram style guide

The diagram engine generates SVGs from JavaScript data specs in `tools/diagrams/specs/`. Read [tools/diagrams/README.md](tools/diagrams/README.md) for the spec schema and grid routing rules.

To add or update a diagram:

1. Create or edit `tools/diagrams/specs/<name>.mjs` (lowercase letters, digits, and hyphens).
2. Generate the SVGs and manifest, verify freshness, and run the diagram tests:

   ```bash
   node tools/diagrams/build.mjs
   node tools/diagrams/build.mjs --check
   node --test "tools/diagrams/*.test.mjs"
   ```

3. Commit the spec, `docs/diagrams/<name>.svg`, `docs/diagrams/<name>.narrow.svg`, and `docs/diagrams/manifest.json` together.

### Diagram style guide

The engine draws quiet hairline tiles, regular-weight role-colored names, and dim lines with labels beside them.

- **Node roles.** `component` (default) and `boundary-note` are neutral tiles with a `3px` corner radius. `actor` is rounded, `data` is a cylinder, `attacker` is dashed red, and `control` is indigo with a top bar. Use `control` only for enforcing nodes. Set `stack: true` on replicated services.
- **Edge kinds.** Use `flow` (default, solid neutral), `control` (dashed indigo), `telemetry` (dashed amber, telemetry only), `attack` (solid red), or `blocked` (dash-dot red). Non-blocked edges have a start dot and an arrowhead. A `blocked` edge has a stop bar, and starts with a dot only when `stopAt` is `'to'`.
- **Zone kinds.** Zones have `1px` borders and bottom-right labels: `group` (default, solid neutral), `trust` (dashed neutral), `vnet` (solid blue border, pale blue fill), and `subnet` (dashed blue in `vnet`). Zones must be apart or nested, and must not cover unlisted nodes.
- **Accuracy.** Point arrows from the initiator to the dependency, and never set `twoWay`. Put stop bars at the enforcing control. Keep external destinations and private-endpoint services outside the virtual network. Keep private endpoints and Azure Firewall inside it. Use full product names, one per tile. Number attack steps in order from `1`.
- **Text limits.** The build fails if a word is wider than its box. It also fails if a label needs more than 3 lines, a sublabel more than 2, or an item more than 2. Wide edge labels stay on 1 line up to 16 characters, or wrap to 2. The build also fails if an edge label or step number has no room after 20 passes.
- **Test limits.** The diagram tests fail if an SVG is over 20,000 bytes. They also fail if an edge runs within 12 units of a zone border for over 24 units, or if any edges cross. They also reject unrounded corners, more than 2 bends per edge, corner arcs under radius 6, and inner segments under 16 units.
- **Theme and layouts.** SVGs read `--dg-*` tokens from `tokens.css` for the site theme. Keep wide SVGs to `877` units or less for the `11.4px` floor on a tablet (tests reject `878` to `899` and `995` or more). From `768` to `1279px`, the drawing extends `1rem` into the article padding for that floor, while the caption, summary, and link stay in the text column. Without `narrow`, the engine transposes `grid`. Write `narrow` when the transposed grid has more than two node columns. Both grids must place every node. Narrow node columns must be at least `96` units wide.
- **Title and description.** Set a concise `title` for the caption and `<title>`. Set a full-sentence `description` for `<desc>` and **Text description**.

### Diagram palette token mapping

`docs/stylesheets/guide/tokens.css` defines every `--dg-*` variable in `:root` and `.dark`. For standalone viewing, each SVG embeds light fallbacks and a `@media (prefers-color-scheme:dark)` fallback block. To change a color, change it in `docs/stylesheets/guide/tokens.css` and in `PALETTE` in `tools/diagrams/svg.mjs`, then rebuild the diagrams. No check compares the two copies.

| Variable | Light value | Dark value | Used for |
|---|---|---|---|
| `--dg-font` | `var(--g-font-sans)` | `var(--g-font-sans)` | All diagram text |
| `--dg-fg` | `#3b4356` | `#b3bac7` | Neutral node labels |
| `--dg-muted` | `#5b6477` | `#8d96a8` | Neutral sublabels, bullet dots, `group` and `trust` zone labels, legend text |
| `--dg-flow-label` | `#4b5466` | `#a3abbb` | `flow` edge labels |
| `--dg-surface` | `#f5f6fa` | `#141821` | Neutral node fills, `data` cylinder fills, front stacked card |
| `--dg-surface-border` | `#dce0ec` | `#222938` | Neutral node borders, stacked card borders, legend divider rule |
| `--dg-data-line` | `#7d879b` | `#6c7790` | `data` cylinder outlines and lid lines, `actor` node borders |
| `--dg-line` | `#848da0` | `#5f6a80` | `flow` edge lines, start dots, and arrowheads |
| `--dg-zone` | `#f9fafd` | `#0d1018` | `group` and `trust` zone fills, back stacked card |
| `--dg-zone-line` | `#7b859c` | `#5d677c` | `group` and `trust` zone borders |
| `--dg-vnet-fill` | `#f4f6fd` | `#0d1122` | `vnet` zone fill |
| `--dg-vnet-line` | `#7280cc` | `#4e5fb8` | `vnet` and `subnet` zone borders |
| `--dg-accent` | `#3949ab` | `#8c9eff` | `control` node labels, `control` edge labels |
| `--dg-accent-sub` | `#47559e` | `#7f90e8` | `control` node sublabels and bullet dots, `vnet` and `subnet` zone labels |
| `--dg-accent-surface` | `#eef0fb` | `#131933` | `control` node fills |
| `--dg-accent-border` | `#d0d6f0` | `#212b54` | `control` node borders |
| `--dg-accent-line` | `#6f7cc9` | `#5266c4` | `control` edge lines, start dots, and arrowheads |
| `--dg-grad-from` | `#0f1b3d` | `#5c6fd6` | Left end of the top bar on `control` nodes |
| `--dg-grad-to` | `#3949ab` | `#8c9eff` | Right end of the top bar on `control` nodes |
| `--dg-amber` | `#7d4e00` | `#e5b04a` | `telemetry` edge labels |
| `--dg-amber-line` | `#b07d1f` | `#85642a` | `telemetry` edge lines, start dots, and arrowheads |
| `--dg-risk` | `#cf222e` | `#ff7b72` | `attacker` borders, text, and bullet dots, plus `attack` and `blocked` lines, dots, arrowheads, stop bars, and labels |
| `--dg-risk-surface` | `#fff0ef` | `#291316` | `attacker` node fills |
| `--dg-risk-strong` | `#cf222e` | `#da3633` | Step number circles |
| `--dg-on-risk` | `#ffffff` | `#ffffff` | Numerals in step number circles |

## Writing rules

Follow these house rules on every page, and in every data summary, diagram label, and alt text:

- **Sentence case.** Capitalize only the first word, proper nouns, acronyms, and exact upstream OWASP titles in risk H1s. Never skip heading levels.
- **One name per thing.** Use `MCP server`, `MCP client`, `Streamable HTTP`, `stdio`, `opaque state handle`, and `MCP specification 2026-07-28`. Use full Azure product names on first mention on a page (`Azure API Management`, `Microsoft Entra ID`, `Azure Virtual Network`), then the short form (`API Management`, `Entra ID`, `virtual network`). Do not use informal abbreviations such as `APIM`, `VNet`, or `NSG` in prose.
- **Dated status claims with sources.** Never type "GA" or "Preview" in prose. Reference capabilities in `docs/data/azure_services.yml` with `[[cap:ID]]` or `[[status:ID]]`, each backed by a primary `source` URL and ISO 8601 `checked` date.
- **Punctuation and voice.** Address the reader as "you" in active voice and present tense. Use straight quotes and standard periods or commas. Never use em dashes, en dashes, or decorative emojis.
- **Specification changes.** Call out changes from earlier MCP versions in a `!!! spec "Changed in 2026-07-28"` admonition that links to `docs/whats-new.md`.

## Checks

Run the full static verification suite before you open a pull request:

```bash
python tools/verify/run_all.py
```

Pass `--site site` to keep the built output in `site/` for browser and Lighthouse checks.

| Check | Command | What it proves |
|---|---|---|
| Static suite | `python tools/verify/run_all.py [--site DIR]` | Runs strict `properdocs build` and every static check below in order. |
| Anchors | `python tools/verify/check_anchors.py DIR` | Every baseline URL and `#anchor` in `tests/baseline/anchors.txt` still resolves. |
| Internal links | `python tools/verify/check_links.py DIR` | Every internal `href`, `src`, and `#anchor`, plus every moved-anchor target in `#guide-moved-anchors` `data-json`, resolves under the GitHub Pages base path. Any link with no scheme and no host counts as internal. |
| Content parity | `python tools/verify/check_parity.py DIR` | No baseline sentence in `tests/baseline/sentences.jsonl` disappeared without an approval entry. |
| Images | `python tools/verify/check_images.py DIR` | Every image under `docs/` is at most 200 KiB (3 MiB total) and built `<img>` tags have real alt text, `loading="lazy"`, `width`, and `height`. |
| Conformance | `python tools/verify/check_conformance.py DIR` | All 10 risk pages match the 9-section template, keep legacy IDs, pass front matter validation, and no page has `<!-- guide:stub -->`. |
| Code snippets | `python tools/verify/check_snippets.py` | Fenced Python, JSON, JSONC, YAML, XML (including API Management policy), and Kusto blocks parse cleanly, and Bicep blocks compile when `bicep` or `az` is on `PATH`. |
| Contrast | `python tools/verify/check_contrast.py` | Every light and dark token pair in `docs/stylesheets/guide/tokens.css` (resolved against the `mkdocs-shadcn` palette) meets WCAG AA contrast. |
| Hook tests | `python -m pytest tests/hook -q` | Unit tests for `hooks/guide_lib/` data loading, tokens, markers, decoration, and conformance. |
| Diagram tests and freshness | `node --test "tools/diagrams/*.test.mjs"` and `node tools/diagrams/build.mjs --check` | Diagram engine tests pass and committed SVGs match `build.mjs` output byte for byte. |
| Browser suite | `python -m pytest tests/e2e --site DIR` | Accessibility (axe), chrome and layout checks, content rendering checks (`test_content.py`), print styles, search, consent, redirects, and page weight in Chromium. Includes `test_diagram_text_is_large_enough_to_read` in `tests/e2e/test_layout.py` (`14px` narrow, `11.4px` wide at `390`, `760`, `767`, `768`, and `1280`), `test_diagram_caption_and_description_stay_in_the_text_column_on_a_phone` at `360` and `390`, and `test_page_does_not_scroll_sideways` at `390` (desktop and phone), `768`, `1024`, and `1280`. |
| Visual baselines | `python tests/e2e/container.py --site DIR [-m visual] [--update-baselines]` | Runs the browser suite inside the pinned Playwright container and compares lossless WebP captures against `tests/e2e/baselines/`. |
| Lighthouse CI | `tests/e2e/node_modules/.bin/lhci autorun` | Checks performance and accessibility thresholds from `lighthouserc.json` against `site/`. |
| Interactive guide check | `python .github/skills/verify-mcp-guide/scripts/verify.py launch` | Drives real reader journeys (`drive <feature> --run <id>`, then `cleanup --run <id>`) and saves evidence under `test-results/verify/`. |

### Keeping anchors, parity, and diagrams green

- **Anchors.** Never remove a heading ID that existed before the rehaul. Pin the old ID with `{#old-slug}`, map it in `docs/data/moved_anchors.yml` when a section moves to another page, or add a redirect in `properdocs.yml`.
- **Parity.** When you intentionally remove or rewrite a sentence from a baseline page, add an entry (`page`, `sentence`, `reason`) to `tests/baseline/approved-removals/<page-key>.yml`. Read [tests/baseline/approved-removals/README.md](tests/baseline/approved-removals/README.md) for the file naming rule.
- **Diagrams.** Rerun `node tools/diagrams/build.mjs` after any change to `tools/diagrams/specs/` or the engine, and commit the updated SVGs and `manifest.json`.
- **Visual baselines.** Lossless WebP captures live in `tests/e2e/baselines/` for 5 pages (`/`, `/mcp/mcp03-tool-poisoning/`, `/adoption/deployment-architecture/`, `/mcp/`, and `/reference/components/`) at 3 viewport sizes (`390x844`, `768x1024`, and `1280x800`) in both light and dark schemes. Each baseline captures the first screen from the top of the page, except `/reference/components/`, which captures 3 screens. Captures mask `.g-page-date`, and multi-screen captures also mask the `Navigation` and `Table of contents` landmarks. Whenever a pull request changes a compared page's first screen (or the first 3 screens of `/reference/components/`), regenerate and commit the baselines inside the Playwright container:

  ```bash
  python tests/e2e/container.py -m visual --update-baselines
  ```

## CI and releases

Four workflows in `.github/workflows/` and one Dependabot configuration automate checks and publishing:

| Workflow | Trigger | Behavior |
|---|---|---|
| `.github/workflows/ci.yml` | Every pull request and push to `main` | Runs `tools/verify/run_all.py --site site`, the Playwright browser suite in the pinned container (`tests/e2e/container.py`), and Lighthouse CI. |
| `.github/workflows/deploy-docs.yml` | Push to `main` | Installs `requirements-docs.txt`, runs `properdocs build --strict`, and deploys `site/` to GitHub Pages. |
| `.github/workflows/links.yml` | Mondays at 06:17 UTC and manual `workflow_dispatch` | Builds with `properdocs build`, checks external `http` and `https` links with lychee, and opens or updates one `Broken external links` GitHub issue on failure. |
| `.github/workflows/rollback.yml` | Manual `workflow_dispatch` | Checks out `ref` (default `pre-rehaul`). Installs `requirements-docs.txt`, or for refs without it such as `pre-rehaul`, `mkdocs==1.6.1`, `mkdocs-material==9.7.0`, and `mkdocs-glightbox==0.5.2`. Installs `properdocs==1.6.7` if missing, builds with `properdocs build --strict`, and deploys to GitHub Pages under the same `pages` concurrency group as `deploy-docs.yml`. |

`.github/dependabot.yml` opens weekly grouped pull requests with a 7-day cooldown for GitHub Actions, `requirements-docs.txt`, `tools/verify/requirements.txt`, and npm packages in `tests/e2e` and `tools/verify/kusto`. It ignores major `properdocs` updates, all `mkdocs` updates, and major and minor `mkdocs-shadcn` updates. `mkdocs` stays at `1.6.1` only because `mkdocs-shadcn` and `mkdocs-redirects` require it.

### Rollback

To roll back GitHub Pages to an earlier commit or tag, run the **Roll back docs** workflow (`.github/workflows/rollback.yml`) from the **Actions** tab and set the `ref` input. The default value is `pre-rehaul`.

The `pre-rehaul` tag currently exists only in the maintainer's local clone. Push `pre-rehaul` to GitHub before you rely on the default rollback target.

## Theme upgrades

`requirements-docs.txt` pins `mkdocs-shadcn` at `0.13.0`. Because `mkdocs-shadcn` is pre-1.0 and minor versions change its configuration and templates, Dependabot opens weekly pull requests only for patch updates. One maintainer owns theme upgrades.

Before you merge a `mkdocs-shadcn` upgrade, diff each of the 15 overridden templates under `overrides/templates/` against its new upstream template:

- `overrides/templates/bottom_navigation.html`
- `overrides/templates/bottom_sidebar.html`
- `overrides/templates/datetime.html`
- `overrides/templates/extra_head.html`
- `overrides/templates/footer.html`
- `overrides/templates/header.html`
- `overrides/templates/header_navigation.html`
- `overrides/templates/page.html`
- `overrides/templates/search.html`
- `overrides/templates/seo.html`
- `overrides/templates/sidebar.html`
- `overrides/templates/sidebar_section.html`
- `overrides/templates/toc.html`
- `overrides/templates/partials/repo.html`
- `overrides/templates/partials/site_title.html`

Diff `overrides/sitemap.xml` against ProperDocs' template when you upgrade `properdocs`.

To keep future generator changes small, pure Python modules under `hooks/guide_lib/` avoid generator imports, except `hooks/guide_lib/search.py`, which imports ProperDocs' `SearchIndex`. `hooks/guide.py` is the ProperDocs hook adapter.

## Owners

| Area | Scope | Owner |
|---|---|---|
| Theme upgrades | Reviewing Dependabot pull requests for `properdocs` and `mkdocs-shadcn`, and diffing `overrides/templates/` against upstream templates. | Not assigned |
| Sherpa coordination | Maintaining `docs/data/sherpa.yml` camp-to-risk mappings and cross-links with `Azure-Samples/sherpa`. | Not assigned |
| Privacy and consent review | Reviewing WCP cookie consent behavior, `docs/javascripts/guide.js` analytics gating, and legal footer links. | Not assigned |
| Security review skill | Maintaining `skills/mcp-implementation-security-review/` and keeping the site documentation aligned. | Not assigned |

## The security review skill

The MCP implementation security review skill lives in [skills/mcp-implementation-security-review/](skills/mcp-implementation-security-review/SKILL.md). Readers install it with this command:

```bash
npx skills add microsoft/mcp-azure-security-guide --skill mcp-implementation-security-review
```

Whenever you add, rename, or change controls in `skills/mcp-implementation-security-review/SKILL.md`, update [docs/tools/security-review-skill.md](docs/tools/security-review-skill.md) in the same pull request so the site page and the skill stay aligned.
