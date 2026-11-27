---
summary: "Compare the 10 OWASP MCP Top 10 risks by Azure coverage level and primary Azure services."
eyebrow: "OWASP MCP Top 10"
icon: shield-check
---

# OWASP MCP Top 10

Each risk page maps one item in the [OWASP MCP Top 10, 2025 edition](https://owasp.org/projects/mcp-top-10) to Microsoft Azure services, aligned with [Model Context Protocol (MCP) specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28). Use the risk matrix to compare Azure coverage levels and find the services for each risk.

## Coverage method

Each risk gets a coverage level based on whether generally available Azure services enforce its core mitigations without preview capabilities or custom middleware. The score checks the core mitigations in the upstream OWASP prevention list and each risk page's Key takeaways. Maintainers re-score a risk when an Azure capability reaches general availability or when the OWASP MCP Top 10 or MCP specification changes. Coverage reflects the verified release state of Azure capabilities on 2026-11-26, not risk severity.

<!-- guide:coverage-legend -->

## Reference architecture

A secure MCP deployment on Azure separates controls across 4 planes: identity, client and access, private execution, and observability and detection. The risk matrix maps each OWASP MCP Top 10 risk to the Azure services that enforce controls in those planes.

<!-- guide:diagram reference-architecture -->

## Risk matrix

Each row lists a risk, its Azure coverage level, primary Azure services, primary crosswalk IDs, and matching [Sherpa workshop](../workshop/index.md) camps. Camps marked mention only name the risk in workshop documentation without a hands-on lab step. Read the [OWASP framework crosswalk](crosswalk.md) for mapping rationale and the [MCP security incidents](incidents.md) catalog for disclosed events.

<!-- guide:risk-matrix -->

## Azure service catalog

Open the [Azure services](azure-services.md) catalog to browse every Azure service cited in this guide by category. Each entry lists checked capabilities, release statuses, and the guide pages that cover that service.

