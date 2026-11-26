---
summary: "Compare all ten OWASP MCP Top 10 risks, their Azure implementation coverage, mapped Azure services, and capability release statuses."
eyebrow: "OWASP MCP Top 10"
icon: shield-check
---

# OWASP MCP Top 10

This section maps the [OWASP MCP Top 10, 2025 edition](https://owasp.org/projects/mcp-top-10) to Microsoft Azure services, aligned with [Model Context Protocol (MCP) specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28). Use the tables below to compare coverage levels, find Azure services for each risk, and check capability release statuses.

## Coverage method

Each risk receives one of three coverage levels based on whether generally available Azure services enforce the core mitigations in the upstream OWASP prevention list and each risk page's Key takeaways without preview features or custom middleware. Maintainers re-score coverage when an Azure capability moves to general availability or when the OWASP MCP Top 10 or MCP specification changes. Coverage reflects the verified release state of Azure capabilities on 2026-11-26, not the severity of the risk.

<!-- guide:coverage-legend -->

## Reference architecture

A secure MCP deployment on Azure separates controls across four planes: identity, client and access, private execution, and observability and detection. Each row in the risk matrix below maps one OWASP MCP Top 10 risk to the Azure services that enforce controls in those planes.

<!-- guide:diagram reference-architecture -->

## Risk matrix

Each row shows a risk, its Azure coverage level, its primary Azure services, its primary crosswalk IDs, and the camps in the [Sherpa workshop](../workshop/index.md) that cover it. Camps labeled as mention only name the risk in workshop documentation without a hands-on lab step. Review the [crosswalk](crosswalk.md) for framework rationale and the [incidents catalog](incidents.md) for disclosed events.

<!-- guide:risk-matrix -->

## Azure service catalog

This table groups Azure services by architectural category. Each capability badge shows its release status and the date that status was verified. Verify preview and unverified capabilities against current Microsoft Learn documentation before you rely on them in production.

<!-- guide:service-catalog -->

