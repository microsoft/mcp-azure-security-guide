# Search

Search finds a risk by id, title, or former name, finds pages that cover an Azure service, opens a result, and shares a query as a link. ProperDocs' search plugin runs search in the browser against `search/search_index.json` and shows the results in the shadcn theme's search dialog.

## Sub-features

This journey covers seven behaviors:

- `search-keyboard` opens search with Ctrl+K and moves focus into the search box.
- `search-risk` lists a risk's page first for its id and for its title.
- `search-service` lists a page that covers an Azure service first for the service name.
- `search-empty` shows `No results found` for a query with no match.
- `search-open` opens the page for the chosen result.
- `search-phone` opens search from the header button on a phone.
- `search-share` fills the search box and shows results from a `?q=` link.

## How to get to it (user POV)

Readers open search in three ways:

- Press Ctrl+K, or Cmd+K on a Mac.
- Choose the search button in the header. It reads `Search documentation...` at 1024 px and wider and `Search...` below.
- Open a link that ends in `?q=<query>`.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive search --run <run>`.

The journey runs eight steps in order:

1. **Keyboard entry.** Open `/` at 1280 by 800, wait for network idle, and press Ctrl+K. The dialog named `Search` opens, and the searchbox named `Search documentation` receives focus.
2. **Risk id.** Type `MCP03` key by key and wait for a new answer that stops changing. The first link in the `Search` dialog points to `/mcp/mcp03-tool-poisoning/`, which matches `sitefacts.risk_page("MCP03")`.
3. **Risk title.** Clear the box and type the MCP03 title from `risks.yml`, `Tool Poisoning`. The first result is `/mcp/mcp03-tool-poisoning/`.
4. **Azure service.** Clear the box and type `Azure Key Vault`. The first result is one of the pages returned by `sitefacts.service_queries()` for that service, currently `/mcp/azure-services/`.
5. **No match.** Clear the box and type `zzqxv`. The results area, `sitefacts.SEARCH_RESULTS`, reads `No results found` and holds no link.
6. **Open a result.** Clear the box, type `MCP07`, and choose the first result. The browser opens `/mcp/mcp07-authz/`, and its h1 starts with `MCP07`.
7. **Phone entry.** Open `/` at 390 by 844 and tap the header button named `Search...`. The searchbox shows and receives focus.
8. **Shared search link.** Open `/?q=MCP05` in a new tab. The `Search` dialog shows `MCP05` in the box, and the first result is `/mcp/mcp05-command-injection/`.

## Gotchas

Watch for these search behaviors when driving queries:

- Search runs 300 ms after the last `input` event and only for 3 or more characters. `press_sequentially()` and `fill()` both fire `input`.
- A new answer replaces the old one, but clearing the box leaves the old answer on screen. `journeys.search_for()` waits until a new answer replaces the old one and then until it stops changing.
- Search drops a query that arrives before `search_index.json` has loaded. The journey waits for network idle before its first query, and `tests/e2e/test_search.py` sends a query again when nothing comes back.
- `Azure MCP Server` lists two whole pages titled for MCP servers ahead of the Azure services section, because a whole page weighs twice a section. `KNOWN_MISSES` in `tests/e2e/test_search.py` records this. Do not use it as a probe.
- Result links are absolute, and a section result ends in `#<anchor>`. Compare pages with `sitefacts.page_of()`.
- `tests/e2e/test_search.py` checks every risk and service query by filling the search box. This journey adds keyboard, phone, and shared-link entry.
- ProperDocs' `search/main.js` reads `?q=` links into `#properdocs-search-query` in `overrides/templates/search.html`. `docs/javascripts/guide.js` opens the `Search` dialog on load. The input stops `keyup` propagation so `main.js` does not race shadcn's debounced search. Because a shared link runs `main.js` instead of shadcn's input handler, its ranking may differ from typed search.
- `hooks/guide_lib/search.py` strips heading permalinks (`a.headerlink`), `data-search-exclude` elements (such as the banner eyebrow and risk metadata), and inline tags outside code blocks, then reindexes each page after the build. Results contain no pilcrow marks and keep punctuation next to linked words. `docs/stylesheets/guide/base.css` draws the search focus ring inset on `#search-dialog [data-slot="command-input-wrapper"]` so the dialog border does not clip it.
