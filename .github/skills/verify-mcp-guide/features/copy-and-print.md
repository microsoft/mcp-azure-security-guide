# Copy page and print

Readers export a page in two ways. The `Copy page as Markdown` button copies the rendered page as Markdown to paste into an AI chat, while printing drops the site header and navigation and formats `/start/baseline/` for ticking on paper.

## Sub-features

This journey covers five behaviors:

- `copy-button` shows `Copy page as Markdown` when the browser exposes the clipboard API.
- `copy-markdown` announces the copy and writes the title, source URL, content, and tables to the clipboard with tokens rendered as text.
- `print-risk` prints a risk page without the site header or navigation.
- `checklist` renders each baseline checklist item with a read-only checkbox named by the item's text.
- `print-checklist` prints the checklist without the site header or navigation.

## How to get to it (user POV)

Readers trigger copy and print in three ways:

- Choose `Copy page as Markdown` beside the edit button above the page title on any content page. On phones below 768 px, it shows only its icon.
- Run the browser's print command on any page.
- Choose `Start here`, then choose `Minimum safe baseline`.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive copy-and-print --run <run>`. The journey grants `clipboard-read` and `clipboard-write` permissions to the browser context.

The journey runs five steps in order:

1. **Copy button.** Open the MCP03 page at 1280 by 800. The button named `Copy page as Markdown` (`button.g-copy-page`) shows.
2. **Copy page.** Choose `button.g-copy-page`. The status region `.g-copy-page__status` reads `Page copied as Markdown`. The clipboard text starts with `# MCP03: Tool Poisoning`, a blank line, and `Source: <page URL>`. It contains at least one Markdown table and no `[[` token. The journey saves it as `copied-page.md`.
3. **Print a risk page.** Switch the page to print media. No element matching `test_print.CHROME` shows, and the article shows. The journey saves `risk-page.pdf`.
4. **Baseline checklist.** Open `/start/baseline/`. The count of `article input[type=checkbox]` elements equals the 21 `- [ ]` lines in `docs/start/baseline.md`. Every checkbox has an `aria-label` and is disabled.
5. **Print the checklist.** Switch to print media. No element matching `test_print.CHROME` shows. The journey saves `baseline.pdf`.

## Gotchas

Watch for these platform details when driving copy and print:

- The home page omits the page header row (Edit, Copy page as Markdown, previous and next buttons) and the update date, so verify copy on a content page.
- `guide.js` hides the copy button when `navigator.clipboard` is missing. Browsers expose the clipboard only in secure contexts, and `http://127.0.0.1` counts as secure.
- Reading the clipboard requires `clipboard-read` permission. Without it, `navigator.clipboard.readText()` fails.
- The Windows clipboard returns CRLF line endings. The journey normalizes them to LF before comparing text.
- The checkboxes are disabled by design because `pymdownx.tasklist` runs without `clickable_checkbox`. Readers tick them on paper. `hooks/guide_lib/decorate.py` strips extra spaces inside brackets and before punctuation when naming each checkbox with `aria-label`.
- `page.pdf()` works only in headless Chromium.
