# Pre-rehaul baseline report

This report records the guide before the rehaul, so that every later change can be checked against it. It was measured on 2026-11-26 from commit `10b2ab9` on `main`, which the live site has served since 2026-09-17. The build used Python 3.12.10, mkdocs 1.6.1, mkdocs-material 9.7.0, and mkdocs-glightbox 0.5.2, the versions that CI pins.

## Baseline files

| File | Content |
|---|---|
| `anchors.txt` | 152 URL paths and anchors that must keep resolving: 17 page paths and 135 heading ids. The 20 site anchors that Markdown files in `docs/`, `README.md`, and `skills/` link to are all among them. |
| `sentences.jsonl` | 2,273 normalized sentences from the main content of the 17 pages, one `{"page", "sentence"}` record per line. |
| `approved-removals/` | One `<page-key>.yml` file per page for sentence removals that a reviewer approved. It is empty at baseline. Its `README.md` shows the format. |

Paths start at the site root. `/` is the home page, and `/mcp/mcp03-tool-poisoning/#understanding-the-risk` is a heading on a risk page.

To regenerate both files from a build of the same commit, run:

```
python -m mkdocs build --strict -d .scratch/baseline/site-main
python tools/verify/baseline.py .scratch/baseline/site-main
```

A second run writes byte-identical files. A build with `site_url` set gives the same two files.

## Site

- Pages: 17. They are the home page, 5 adoption pages, 10 risk pages, and the workshop page.
- Strict build: 0 warnings.
- Image files under `docs/`: 20 files, 21,980.2 KiB (21.47 MiB).
- Largest image file: `images/banner.gif`, 4,470.9 KiB. Only `README.md` uses it.
- Largest image on a page: `images/mcp07-scenario.png`, 1,646.4 KiB.

### Page weight

Each row is the HTML file plus the local images in the main content, as bytes on disk. CSS, JavaScript, and fonts are not included. The number after the image weight is the image count.

| Page | HTML | Images | Total |
|---|---:|---:|---:|
| / | 43.9 KiB | 520.5 KiB (2) | 564.4 KiB |
| /adoption/deployment-architecture/ | 49.4 KiB | 0.0 KiB (0) | 49.4 KiB |
| /adoption/development-best-practices/ | 91.1 KiB | 0.0 KiB (0) | 91.1 KiB |
| /adoption/enterprise-patterns/ | 89.8 KiB | 0.0 KiB (0) | 89.8 KiB |
| /adoption/migration-guidance/ | 53.6 KiB | 0.0 KiB (0) | 53.6 KiB |
| /adoption/when-to-use-mcp/ | 43.4 KiB | 0.0 KiB (0) | 43.4 KiB |
| /mcp/mcp01-token-mismanagement/ | 34.7 KiB | 1,557.7 KiB (2) | 1,592.4 KiB |
| /mcp/mcp02-privilege-escalation/ | 33.6 KiB | 1,140.9 KiB (2) | 1,174.5 KiB |
| /mcp/mcp03-tool-poisoning/ | 33.9 KiB | 1,537.9 KiB (2) | 1,571.8 KiB |
| /mcp/mcp04-supply-chain/ | 33.6 KiB | 1,482.4 KiB (1) | 1,515.9 KiB |
| /mcp/mcp05-command-injection/ | 33.0 KiB | 1,723.7 KiB (2) | 1,756.8 KiB |
| /mcp/mcp06-prompt-injection/ | 34.2 KiB | 1,530.2 KiB (2) | 1,564.4 KiB |
| /mcp/mcp07-authz/ | 33.1 KiB | 1,717.9 KiB (2) | 1,751.1 KiB |
| /mcp/mcp08-telemetry/ | 33.8 KiB | 1,580.8 KiB (1) | 1,614.5 KiB |
| /mcp/mcp09-shadow-servers/ | 32.9 KiB | 1,634.9 KiB (1) | 1,667.8 KiB |
| /mcp/mcp10-context-oversharing/ | 33.4 KiB | 1,545.6 KiB (1) | 1,579.0 KiB |
| /workshop/ | 32.3 KiB | 0.0 KiB (0) | 32.3 KiB |

The workshop image loads from azure-samples.github.io, so its weight is not in the table. All 10 risk pages exceed the plan's 1 MB budget because of their scenario images.

## Check results on main

| Check | Command | Result |
|---|---|---|
| Build | `python -m mkdocs build --strict -d <site-dir>` | PASS, 0 warnings |
| Anchors | `python tools/verify/check_anchors.py <site-dir>` | PASS, 152 of 152 entries resolve |
| Parity | `python tools/verify/check_parity.py <site-dir>` | PASS, 2,273 sentences, 0 missing |
| Links | `python tools/verify/check_links.py <site-dir>` | FAIL, 23 of 1,051 internal links are broken, all in `404.html` |
| Images | `python tools/verify/check_images.py <site-dir>` | FAIL, 34 problems |

`python tools/verify/run_all.py` builds the site into a temporary directory under `.scratch`, runs the four checks, and prints a PASS or FAIL table.

### Why the links check fails on main

`mkdocs.yml` has no `site_url`. Without it, MkDocs writes root-relative links into `404.html`, such as `/assets/stylesheets/main.618322db.min.css`. GitHub Pages serves the site under `/mcp-azure-security-guide/`, so these 23 links point outside the site. On the live site, `https://microsoft.github.io/mcp-azure-security-guide/no-such-page/` returns this page, and its stylesheet URL returns HTTP 404. A reader who opens a broken URL gets an unstyled page whose navigation links leave the site. The 17 content pages have no broken links.

A build with `site_url: https://microsoft.github.io/mcp-azure-security-guide/` passes the links check with 0 of 1,068 links broken. The anchors and parity checks pass on that build too. Backlog item UX07 sets `site_url` in Phase 1.

### How far the images check is from passing

- 14 of the 20 image files are over 200 KiB. The 10 scenario PNGs and `mcp06-scenario.old` are 1,058.5 KiB to 1,646.4 KiB each.
- The total is 21.47 MiB. That is 18.47 MiB over the 3 MiB budget, or 7.2 times the budget.
- None of the 19 images in page content has `loading="lazy"`, `width`, or `height`.
- 10 images have alt text that is only an id, such as "MCP05 Scenario". The home page hero image is one of them.
- `images/mcp06-scenario.old` is a 1,536.8 KiB PNG file with another extension. The check finds it by its file header. MkDocs publishes it, and the live site serves it.

### Proof that the checks catch breakage

A script copied the main build, broke each copy on purpose, ran the checks, and then deleted the copies.

| Change to the copy | Result |
|---|---|
| Removed the `understanding-the-risk` heading id from MCP05 | Anchors FAIL on that entry. Links FAIL on the 3 table of contents and permalink links to it. |
| Removed the sentence "Command injection cannot be reliably prevented by inspection alone." | Parity FAIL, with the sentence listed under `/mcp/mcp05-command-injection/` |
| Changed the MCP06 link on MCP05 to `../mcp06-prompt-injectoin/` | Links FAIL with "no file mcp/mcp06-prompt-injectoin" |
| Approved the removed sentence in `mcp__mcp05-command-injection.yml` | Parity PASS with 1 approved removal |
| Put that approval in `index.yml` instead | Parity exits 1 and names the right file |
| Ran parity with `--page /workshop/`, then with `--page mcp__mcp05-command-injection` | PASS, then FAIL |
| Changed quotes, dashes, and whitespace in three sentences | Parity PASS |
| Changed one word in a sentence | Parity FAIL on that sentence |
| Replaced `workshop/` with a mkdocs-redirects stub that points to a moved copy | Anchors PASS |
| Pointed that stub at a missing page | Anchors FAIL on all 7 workshop entries |

## Accessibility

axe-core 4.14.1 scanned every page with its default rules, at 1280 and 390 pixels wide, in light and dark mode. That is 68 scans. The scans blocked every request to another host and set dark mode by emulating `prefers-color-scheme`. The page background confirms the mode: `rgb(255, 255, 255)` in light mode and `rgb(30, 33, 41)` in dark mode. The raw results are in `.scratch/baseline/a11y.json`, which is not committed.

No page has a critical violation. Every page has serious violations. These are the rules that fired:

| Rule | Impact | Where | Runs |
|---|---|---|---|
| `aria-dialog-name` | serious | Material's search dialog, `.md-search`, 1 node on each page | All |
| `color-contrast` | serious | The footer copyright line, `.md-copyright`, 1 node on each page | Light mode only |
| `link-in-text-block` | serious | Links in paragraphs that differ from the text only by color, 61 nodes on 17 pages | All |
| `scrollable-region-focusable` | serious | A table that scrolls on `/adoption/migration-guidance/` | 390 pixels only |
| `heading-order` | moderate | The skip from H1 to H3 on all 10 risk pages | All |
| `landmark-unique` | moderate | A code block on `/adoption/development-best-practices/` | All |

Number of critical and serious rules that fired, per page and run, written as critical / serious:

| Page | 1280 light | 1280 dark | 390 light | 390 dark | Rule ids |
|---|---|---|---|---|---|
| / | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /adoption/deployment-architecture/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /adoption/development-best-practices/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /adoption/enterprise-patterns/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /adoption/migration-guidance/ | 0 / 3 | 0 / 2 | 0 / 4 | 0 / 3 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious), scrollable-region-focusable (serious) |
| /adoption/when-to-use-mcp/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /mcp/mcp01-token-mismanagement/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /mcp/mcp02-privilege-escalation/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /mcp/mcp03-tool-poisoning/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /mcp/mcp04-supply-chain/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /mcp/mcp05-command-injection/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /mcp/mcp06-prompt-injection/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /mcp/mcp07-authz/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /mcp/mcp08-telemetry/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /mcp/mcp09-shadow-servers/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /mcp/mcp10-context-oversharing/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |
| /workshop/ | 0 / 3 | 0 / 2 | 0 / 3 | 0 / 2 | aria-dialog-name (serious), color-contrast (serious), link-in-text-block (serious) |

## Visual baseline

The run also saved 102 full-page screenshots in `.scratch/baseline/screenshots`, which are not committed. They cover the 17 pages at 390, 768, and 1280 pixels wide in light and dark mode. They total 45.5 MiB, and the tallest is 13,976 pixels. The screenshots use fallback fonts, because the run blocks the Google Fonts requests.

To repeat the screenshots and the scans, run:

```
python -m playwright install chromium
npm install axe-core --prefix .scratch/baseline
python tools/verify/browser_baseline.py .scratch/baseline/site-main
```

## Live site

The live `sitemap.xml` lists no URLs. MkDocs writes a URL into the sitemap only when `site_url` is set, and the local build gives the same empty file. A scanner that reads its page list from the sitemap, such as the pa11y-ci job in the plan, scans nothing until `site_url` is set.

The comparison therefore used the 17 page URLs of the local build and the search index of each site. All 17 live pages are byte-identical to the local build. `404.html`, `sitemap.xml`, and `search/search_index.json` are identical too. No page differs.

The live site serves three files that no page uses:

- `overrides/main.html`, the raw Jinja template. MkDocs copies it because `custom_dir` sits inside `docs/`.
- `images/mcp06-scenario.old`, 1,536.8 KiB.
- `images/banner.gif`, 4,470.9 KiB. `README.md` shows it through its repository path.

## Notes for later phases

- Do not delete `images/banner.gif` as unused in UX09 without moving it, because `README.md` shows it.
- `docs/overrides/main.html` points `og:image` at `images/owasp-mcp-guide.png?v=3`. Converting that file to WebP breaks link previews unless the PNG URL keeps working. `anchors.txt` does not cover this URL, because no Markdown file links to it.
