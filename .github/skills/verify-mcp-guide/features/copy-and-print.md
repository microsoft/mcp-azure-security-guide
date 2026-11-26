# Copy page and print

Readers export a page in two ways. The `Copy page as Markdown` button copies the rendered page as Markdown for pasting into an AI chat. Printing drops the site header and navigation, and `/start/baseline/` formats the baseline checklist to tick on paper.

## Sub-features

- `copy-button` shows `Copy page as Markdown` when the browser provides the clipboard API.
- `copy-markdown` announces the copy and writes the title, source URL, content, and tables to the clipboard with tokens rendered as text.
- `print-risk` prints a risk page without the site header or navigation.
- `checklist` renders each baseline checklist item with a read-only checkbox named by the item's text.
- `print-checklist` prints the checklist without the site header or navigation.

## How to get to it (user POV)

- Choose the copy icon button beside the edit button above the page title.
- Run the browser's print command on any page.
- Choose `Start here`, then choose `Minimum safe baseline`.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive copy-and-print --run <run>`. The journey grants the browser context `clipboard-read` and `clipboard-write` permissions.

The journey runs these steps in order:

1. **Copy button.** Open the MCP03 page at 1280 by 800. The button named `Copy page as Markdown` (`button.g-copy-page`) shows.
2. **Copy page.** Choose `button.g-copy-page`. The status region `.g-copy-page__status` reads `Page copied as Markdown`. The clipboard text starts with `# MCP03: Tool Poisoning`, a blank line, and `Source: <page URL>`. It contains at least one Markdown table and no `[[` token. The journey saves it as `copied-page.md`.
3. **Print a risk page.** Switch the page to print media. No element matching `test_print.CHROME` shows, and the article shows. The journey saves `risk-page.pdf`.
4. **Baseline checklist.** Open `/start/baseline/`. The count of `article input[type=checkbox]` elements equals the count of `- [ ]` lines in `docs/start/baseline.md`, which is 21. Every checkbox has an `aria-label` and is disabled.
5. **Print the checklist.** Switch to print media. No element matching `test_print.CHROME` shows. The journey saves `baseline.pdf`.

## Gotchas

- `guide.js` hides the copy button when `navigator.clipboard` is missing. Browsers expose the clipboard only in secure contexts, and `http://127.0.0.1` counts as secure.
- Reading the clipboard requires the `clipboard-read` permission. Without it, `navigator.clipboard.readText()` fails.
- The Windows clipboard returns CRLF line endings. The journey converts them to LF before comparing text.
- The checkboxes are disabled by design because `pymdownx.tasklist` runs without `clickable_checkbox`. Readers tick them on paper.
- `page.pdf()` works only in headless Chromium.
