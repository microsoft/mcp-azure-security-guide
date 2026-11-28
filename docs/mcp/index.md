---
summary: "Compare all 10 OWASP MCP Top 10 risks by Azure coverage and primary services."
eyebrow: "OWASP MCP Top 10"
icon: shield-check
---

# OWASP MCP Top 10

Each risk page maps one [OWASP MCP Top 10, 2025 edition](https://owasp.org/projects/mcp-top-10) risk to Microsoft Azure services, aligned with [Model Context Protocol (MCP) specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28).

## Coverage method

Coverage shows whether generally available Azure services enforce core mitigations without preview capabilities or custom middleware. Scores check core mitigations in the upstream OWASP prevention list and each risk's Key takeaways. Maintainers re-score a risk when a capability reaches general availability or the OWASP MCP Top 10 or MCP specification changes. Levels reflect verified Azure capability status on 2026-11-26, not risk severity.

<!-- guide:coverage-legend -->

## Reference architecture

A secure MCP deployment on Azure runs MCP servers, Azure Private Link private endpoints, and Azure Firewall inside an Azure Virtual Network. Platform services stay outside the virtual network. Observability and detection services collect logs and traces. The matrix maps each risk to its Azure services.

<!-- guide:diagram reference-architecture -->

## Risk matrix

Select a risk for its Azure controls. Crosswalk cells list primary IDs only. [Sherpa workshop](../workshop/index.md) camps marked mention only cite the risk in docs without a hands-on lab step. See [OWASP framework crosswalk](crosswalk.md) for rationale and [MCP security incidents](incidents.md) for disclosed events.

<!-- guide:risk-matrix -->

## Azure service catalog

Open [Azure services](azure-services.md) to browse every cited service by category. Each entry lists checked capabilities, release status, and page links.

