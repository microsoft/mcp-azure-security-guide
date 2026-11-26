# Azure services catalog

The page `/mcp/azure-services/` lists every service in `azure_services.yml`, grouped by category. Each service has a link to its product documentation, the risks and pages that cover it, and its capabilities with their status badges.

## Sub-features

- `services-menu` opens the catalog from the menu.
- `services-catalog` has one section for each service in the data file.
- `services-deep-link` scrolls to a service from a `#<service id>` link.
- `services-details` shows the product link, the covering risks, and the capabilities with their status.
- `services-covered-in` opens a covering risk's page from its chip.

## How to get to it (user POV)

- Choose the `OWASP MCP Top 10` tab, then `Azure services` in the menu.
- Search for a service name.
- Open a link to `/mcp/azure-services/#<service id>`.

## Driving it with verify.py

Preconditions:

- `verify.py doctor --run <run>` passes.
- Run `verify.py drive azure-services --run <run>`. The journey runs the steps below in order.

- **Reach from the menu.** Open `/mcp/` at 1280 by 800 and choose the link named `Azure services` in the navigation named `Navigation`. `/mcp/azure-services/` opens with the h1 `Azure services`.
- **Catalog.** The ids of the `section.g-service h3` headings equal the 34 service ids in `azure_services.yml`.
- **Deep link.** Open `/mcp/azure-services/#key-vault`. The heading `h3#key-vault` reads `Azure Key Vault` and sits inside the viewport.
- **Service details.** In the `section.g-service` that holds that heading, the link named `Product documentation` points to the service `url`. The `.g-service__pages .g-chip__id` chips list the covering risks that `journeys.covering_risks("key-vault")` returns: `MCP01`, `MCP06`, and `MCP07` today. The `.g-service__capabilities li` items list each key-vault capability name with its status label, `RBAC secret management` with `Generally available`.
- **Open a covering risk.** Choose the first chip after `Covered in:`. The MCP01 page opens, and its h1 starts with `MCP01`.

## Gotchas

- `Covered in:` lists every risk whose `risks.yml` entry names the service, and every risk whose page cites the service or one of its capabilities with a `[[svc:]]`, `[[cap:]]`, `[[status:]]`, or `[[capnote:]]` token. That is why MCP06 and MCP07 appear for key-vault, although only MCP01 lists it in `risks.yml`.
- The category headings come from `overrides/partials/guide/labels.html`, not from the data file.
- The service count follows `azure_services.yml`. The journey reads it from there, so adding a service needs no journey change.
- Each capability badge ends with `· checked <date>`. Compare the label before the dot.
