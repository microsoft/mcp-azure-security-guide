# Search

Search finds a risk by id, title, or former name, finds pages that cover an Azure service, opens a result, and shares a query as a link. Material for MkDocs runs search in the browser against `search/search_index.json`.

## Sub-features

This journey covers seven behaviors:

- `search-keyboard` opens search with `/` and moves focus into the search box.
- `search-risk` lists a risk's page first for its id and for its title.
- `search-service` lists a page that covers an Azure service first for the service name.
- `search-empty` shows `No matching documents` for a query with no match.
- `search-open` opens the page for the chosen result.
- `search-share` fills the search box and shows results from a `?q=` link.
- `search-phone` opens search from the header button on a phone.

## How to get to it (user POV)

Readers open search in four ways:

- Press `/`, `s`, or `f` while focus is outside a text field.
- Choose the search box in the header at 960 px and wider.
- Tap the magnifier button in the header on a phone.
- Open a link that ends in `?q=<query>`. The share button in the search box copies one.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive search --run <run>`.

The journey runs eight steps in order:

1. **Keyboard entry.** Open `/` at 1280 by 800 and press `/`. The textbox named `Search` (`input.md-search__input`) receives focus.
2. **Risk id.** Type `MCP03` key by key and wait until the results stop changing. The first `.md-search-result__link` points to `/mcp/mcp03-tool-poisoning/`, which matches `sitefacts.risk_page("MCP03")`.
3. **Risk title.** Clear the box and type the MCP03 title from `risks.yml`, `Tool Poisoning`. The first result is `/mcp/mcp03-tool-poisoning/`.
4. **Azure service.** Clear the box and type `Azure Key Vault`. The first result is one of the pages returned by `sitefacts.service_queries()` for that service, currently `/mcp/azure-services/`.
5. **No match.** Clear the box and type `zzqxv`. `.md-search-result__meta` reads `No matching documents`, and the result list is empty.
6. **Open a result.** Clear the box, type `MCP07`, and choose the first result. The browser opens `/mcp/mcp07-authz/`, and its h1 starts with `MCP07`.
7. **Shared search link.** Open `/?q=MCP05` in a new tab. The search box holds `MCP05`, and the first result is `/mcp/mcp05-command-injection/`.
8. **Phone entry.** Open `/` at 390 by 844 and tap `header label.md-header__button[for='__search']`. The search box shows and receives focus.

## Gotchas

Watch for these Material search behaviors when driving queries:

- Material reads the query on `keyup`. `fill()` alone does not update results, so type with `press_sequentially()`.
- Results come from a web worker and pass through prefix matches while typing. Wait until the result list stops changing, as `journeys.search_results()` does, instead of sleeping for a fixed time.
- `Azure MCP Server` ranks the MCP09 page ahead of the Azure services section. `KNOWN_MISSES` in `tests/e2e/test_search.py` records this Material ranking limit. Do not use it as a probe.
- Result links carry `?h=<terms>` for highlighting. Compare pages with `sitefacts.page_of()`.
- `tests/e2e/test_search.py` checks every risk and service query through `?q=` links. This journey adds typed entry and phone entry.
