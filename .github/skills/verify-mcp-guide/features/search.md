# Search

Search lets a reader find a risk by its id, title, or former name, find the pages that cover an Azure service, open a result, and share a search as a link. Material for MkDocs runs the search in the browser from `search/search_index.json`.

## Sub-features

- `search-keyboard` opens search with `/` and puts focus in the search box.
- `search-risk` lists a risk's page first for its id and for its title.
- `search-service` lists a page that covers an Azure service first for the service name.
- `search-empty` says `No matching documents` for a query with no match.
- `search-open` opens the page of the result the reader chooses.
- `search-share` fills the box and shows results from a `?q=` link.
- `search-phone` opens search from the header button on a phone.

## How to get to it (user POV)

- Press `/`, `s`, or `f` while focus is outside a text field.
- Choose the search box in the header at 960 px and wider.
- Tap the magnifier button in the header on a phone.
- Open a link that ends in `?q=<query>`. The share button in the search box copies one.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive search --run <run>`. The journey runs the steps below in order.

- **Keyboard entry.** Open `/` at 1280 by 800 and press `/`. The textbox named `Search` (`input.md-search__input`) has focus.
- **Risk id.** Type `MCP03` key by key. Once the results stop changing, the first `.md-search-result__link` points to `/mcp/mcp03-tool-poisoning/`, the page `sitefacts.risk_page("MCP03")` returns.
- **Risk title.** Clear the box and type the MCP03 title from `risks.yml`, `Tool Poisoning`. The first result is the same page.
- **Azure service.** Clear the box and type `Azure Key Vault`. The first result is one of the pages that `sitefacts.service_queries()` lists for that service. Today it is `/mcp/azure-services/`.
- **No match.** Clear the box and type `zzqxv`. `.md-search-result__meta` reads `No matching documents`, and the list has no result.
- **Open a result.** Clear the box, type `MCP07`, and choose the first result. The browser opens `/mcp/mcp07-authz/`, and its h1 starts with `MCP07`.
- **Shared search link.** Open `/?q=MCP05` in a new tab. The search box holds `MCP05`, and the first result is `/mcp/mcp05-command-injection/`.
- **Phone entry.** Open `/` at 390 by 844 and tap `header label.md-header__button[for='__search']`. The search box shows and has focus.

## Gotchas

- Material reads the query on `keyup`. `fill()` alone never updates the results, so type with `press_sequentially()`.
- Results come from a web worker and pass through prefix results while the reader types. Wait until the result list stops changing, as `journeys.search_results()` does, not for a fixed time.
- `Azure MCP Server` lists the MCP09 page first instead of the Azure services section. This is a known Material ranking limit, recorded in `KNOWN_MISSES` in `tests/e2e/test_search.py`. Do not use it as a probe.
- Result links carry `?h=<terms>` for highlighting. Compare pages with `sitefacts.page_of()`.
- `tests/e2e/test_search.py` checks every risk and service query through `?q=` links. The journey adds the typed path and the phone entry.
