# Copy page and print

Readers export a page in two ways. The `Copy page as Markdown` button copies the rendered page as Markdown to paste into an AI chat, while printing drops the site header and navigation and formats `/start/baseline/` for ticking on paper. Readers can also tick checklist items on screen, and the page keeps the ticks in the browser.

## Sub-features

This journey covers these behaviors:

- `copy-button` shows `Copy page as Markdown` when the browser exposes the clipboard API.
- `copy-markdown` announces the copy and writes the title, source URL, content, and tables to the clipboard with tokens rendered as text and each checklist item as `[x]` or `[ ]` by its box.
- `print-risk` prints a risk page without the site header or navigation.
- `checklist` renders each baseline checklist item with a clickable checkbox named by the item's text, and a progress line under the last list.
- `tick` ticks a box from a click on its item's text and counts it in the progress line.
- `persist` keeps the ticks after a reload.
- `print-checklist` prints the checklist with its ticks, without the site header, navigation, or `Reset progress` button.
- `reset` clears every tick with `Reset progress`, which then reads `Restore progress`.

## How to get to it (user POV)

Readers trigger copy, print, and ticks in these ways:

- Choose `Copy page as Markdown` beside the edit button above the page title on any content page. On phones below 768 px, it shows only its icon.
- Run the browser's print command on any page.
- Choose `Start here`, then choose `Minimum safe baseline`. Click a box or its item's text, or press Space on a focused box.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive copy-and-print --run <run>`. The journey grants `clipboard-read` and `clipboard-write` permissions to the browser context.

The journey runs eight steps in order:

1. **Copy button.** Open the MCP03 page at 1280 by 800. The button named `Copy page as Markdown` (`button.g-copy-page`) shows.
2. **Copy page.** Click the text of the first review checklist item, then choose `button.g-copy-page`. The status region `.g-copy-page__status` reads `Page copied as Markdown`. The clipboard text starts with `# MCP03: Tool Poisoning`, a blank line, and `Source: <page URL>`. It contains at least one Markdown table, no `[[` token, one `- [x] ` item, and one `- [ ] ` item for each other review item. The journey saves it as `copied-page.md`.
3. **Print a risk page.** Switch the page to print media. No element matching `test_print.CHROME` shows, and the article shows. The journey saves `risk-page.pdf`.
4. **Baseline checklist.** Open `/start/baseline/`. The count of `article input[type=checkbox]` elements equals the 21 `- [ ]` lines in `docs/start/baseline.md`. Every checkbox has an `aria-label` and none is disabled. The status region under the last list reads `0 of 21 done`.
5. **Tick an item.** Click the first item's text. Only the first box is ticked, and the status reads `1 of 21 done`.
6. **Ticks stay after a reload.** Reload the page. The first box is still ticked, and the status reads `1 of 21 done`.
7. **Print the checklist.** Switch to print media. No element matching `test_print.CHROME` shows, and `Reset progress` is hidden. The journey saves `baseline.pdf`, which shows the first box ticked.
8. **Reset progress.** Switch back to screen media and choose `Reset progress`. No box is ticked, the status reads `0 of 21 done`, and the button reads `Restore progress`.

## Gotchas

Watch for these platform details when driving copy, print, and ticks:

- The home page omits the page header row (Edit, Copy page as Markdown, previous and next buttons) and the update date, so verify copy on a content page.
- `guide.js` hides the copy button when `navigator.clipboard` is missing. Browsers expose the clipboard only in secure contexts, and `http://127.0.0.1` counts as secure.
- Reading the clipboard requires `clipboard-read` permission. Without it, `navigator.clipboard.readText()` fails.
- The Windows clipboard returns CRLF line endings. The journey normalizes them to LF before comparing text.
- `pymdownx.tasklist` runs with `clickable_checkbox`, and `guide.js` ticks a box from a click on its item's text. A click on a link inside an item follows the link and leaves the box alone. `hooks/guide_lib/decorate.py` strips extra spaces inside brackets and before punctuation when naming each checkbox with `aria-label`.
- `guide.js` keeps the ticks in `localStorage` under `guide.checklist:<page path>`, one item name per tick. Each journey page opens in a fresh browser context, so every drive starts with no ticks.
- A click on an item's text that ends more than 6 px from where it started is a text selection, not a tick. Click at a fixed position on the item.
- `page.pdf()` works only in headless Chromium.
