# Azure services catalog

The `/mcp/azure-services/` page lists every service in `azure_services.yml`, grouped by category. Each service shows its `Microsoft documentation` link, the risks and pages that cover it, and its capabilities with status badges.

## Sub-features

This journey covers five behaviors:

- `services-menu` opens the catalog from the menu.
- `services-catalog` renders one section for each service in `azure_services.yml`.
- `services-deep-link` scrolls to a service from a `#<service id>` link.
- `services-details` shows the `Microsoft documentation` link, the covering risks, and the capabilities with their status.
- `services-covered-in` opens a covering risk's page from its chip.

## How to get to it (user POV)

Readers reach the catalog in three ways:

- Choose the `OWASP MCP Top 10` tab, then choose `Azure services` in the menu.
- Search for a service name.
- Open a direct link to `/mcp/azure-services/#<service id>`.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive azure-services --run <run>`.

The journey runs five steps in order:

1. **Reach from the menu.** Open `/mcp/` at 1280 by 800 and choose the link named `Azure services` in the navigation named `Navigation`. `/mcp/azure-services/` opens with the h1 `Azure services`.
2. **Catalog.** Check the ids of the `section.g-service h3` headings. They match the 32 service ids in `azure_services.yml`.
3. **Deep link.** Open `/mcp/azure-services/#key-vault`. Once the page stops scrolling, the heading `h3#key-vault` reads `Azure Key Vault` and sits inside the viewport.
4. **Service details.** Inspect the `section.g-service` that contains `h3#key-vault`. The link named `Microsoft documentation` points to the service `url`. The `.g-service__pages .g-chip__id` chips match `journeys.covering_risks("key-vault")`, which returns `MCP01`, `MCP06`, and `MCP07`. The `.g-service__capabilities li` items list each key-vault capability name with its status label, such as `RBAC secret management` with `Generally available`.
5. **Open a covering risk.** Choose the first chip after `Covered in:`. The MCP01 page opens, and its h1 starts with `MCP01`.

## Gotchas

Watch for these catalog rules when reading failures:

- `Covered in:` renders covering risk chips in `.g-service__risks` and lists guide page links on a separate line below inside `.g-service__pages`. It includes every risk whose `risks.yml` entry names the service, plus every risk whose page cites the service or one of its capabilities with `[[svc:]]`, `[[cap:]]`, `[[status:]]`, or `[[capnote:]]`. That is why MCP06 and MCP07 appear for `key-vault` even though only MCP01 lists it in `risks.yml`.
- Category headings come from `overrides/partials/guide/labels.html`, not from `azure_services.yml`.
- The journey reads the service count from `azure_services.yml`, so adding or removing a service needs no journey change.
- Each capability badge places the status text in `.g-badge__label`, a button that opens the badge's hover card with the checked date and source. The catalog prints each note under its capability, so its cards leave the note out. `.g-badge` text includes the closed card, so compare `.g-badge__label` only.
- The theme sets `scroll-behavior: smooth`, so a deep link reaches its heading about a second after the page loads. Read the heading's place once it stops moving, as the journey does.
