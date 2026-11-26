# Copy page and print

Readers take a page out of the guide in two ways. The `Copy page as Markdown` button puts the rendered page on the clipboard as Markdown, ready to paste into an AI chat. Printing drops the site header and navigation. The baseline checklist on `/start/baseline/` is meant to be printed and ticked on paper.

## Sub-features

- `copy-button` shows the `Copy page as Markdown` button when the browser offers the clipboard API.
- `copy-markdown` announces the copy and puts the title, the source URL, the content, and the tables on the clipboard, with tokens rendered as text.
- `print-risk` prints a risk page without the site header or navigation.
- `checklist` gives each baseline checklist item a read-only checkbox named by the item's text.
- `print-checklist` prints the checklist without the site header or navigation.

## How to get to it (user POV)

- The copy icon button beside the edit button, above the page title.
- The browser's print command on any page.
- `Start here`, then `Minimum safe baseline`.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive copy-and-print --run <run>`. The journey grants the browser context the `clipboard-read` and `clipboard-write` permissions and runs the steps below in order.

- **Copy button.** Open the MCP03 page at 1280 by 800. The button named `Copy page as Markdown` (`button.g-copy-page`) shows.
- **Copy page.** Choose it. `.g-copy-page__status`, a status region, reads `Page copied as Markdown`. The clipboard text starts with `# MCP03: Tool Poisoning`, a blank line, and `Source: <page URL>`. It holds at least one Markdown table and no `[[` token. The journey saves it as `copied-page.md`.
- **Print a risk page.** Switch the page to print media. No element that `test_print.CHROME` selects shows, and the article shows. The journey saves `risk-page.pdf`.
- **Baseline checklist.** Open `/start/baseline/`. The number of `article input[type=checkbox]` elements equals the number of `- [ ]` lines in `docs/start/baseline.md`, 21 today. Every checkbox has an `aria-label`, and every checkbox is disabled.
- **Print the checklist.** Switch to print media. No element that `test_print.CHROME` selects shows. The journey saves `baseline.pdf`.

## Gotchas

- `guide.js` hides the copy button when `navigator.clipboard` is missing. Browsers offer the clipboard only in secure contexts, and `http://127.0.0.1` counts as one.
- Reading the clipboard needs the `clipboard-read` permission. Without it, `navigator.clipboard.readText()` fails.
- The Windows clipboard returns CRLF line endings. The journey converts them to LF before it compares the text.
- The checkboxes are disabled by design, because `pymdownx.tasklist` runs without `clickable_checkbox`. A reader ticks them on paper.
- `page.pdf()` works only in headless Chromium.
