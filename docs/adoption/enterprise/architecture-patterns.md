---
summary: "Choose an Azure gateway, isolation model, server catalog, and managed MCP services."
eyebrow: "Adoption · Operate"
icon: sitemap
journey: operate
---

# Emerging enterprise adoption patterns

<!-- guide:journey -->

**Who this is for.** Cloud architects and platform leads pick gateways, isolation boundaries, and managed MCP services.

## Centralized MCP gateway

Route all MCP clients through one gateway for authentication, authorization, rate limits, monitoring, and policy.

| Component | Azure service | Role |
|---|---|---|
| Gateway | [[svc:apim]] or [[svc:ai-gateway]] | Route requests, validate tokens, enforce rate limits |
| Identity | [[svc:entra-id]] | Authenticate callers and issue audience-scoped tokens |
| Registry | [[svc:api-center]] | Catalog approved remote and local MCP servers |
| Monitoring | [[svc:app-insights]] | Track tool usage, errors, and latency |
| Network | [[svc:azure-firewall]] and [[svc:virtual-network]] | Restrict egress and block unauthorized destinations |

Azure offers four gateway options:

- **Azure API Management.** Proxy remote MCP servers with [[cap:apim-mcp-passthrough]]. Wrap REST APIs with [[cap:apim-rest-to-mcp]].
- **Azure AI Gateway.** Route MCP servers with [[cap:ai-gateway-mcp]]. Filter tools with [[cap:ai-gateway-tool-controls]].
- **Application Gateway for Containers.** Route Kubernetes MCP servers with [[cap:app-gateway-containers-mcp]].
- **Microsoft Foundry bring-your-own gateway.** Connect your gateway to Foundry agents with [[cap:foundry-byo-mcp-gateway]].

!!! warning "API Management policy and workspace limits"

    Use [[svc:ai-gateway]] for gateway per-tool allowlists or blocklists. Always enforce tool authorization in MCP server code. API Management applies MCP policies server-wide, not per tool, and workspaces do not support MCP.

Deploy a high-availability gateway to avoid a single point of failure. Keep inbound policies light for low latency.

## Scoped MCP servers by business unit

Each department or business unit deploys its own MCP servers with domain-specific tools. Teams ship independently while central security policies limit the impact of a compromised MCP server.

Split tools by department:

- **Sales.** Read-only CRM queries on one MCP server, and human-approved opportunity updates on a separate writer server.
- **Finance.** Expense lookup, budget queries, and gated invoice generation.
- **HR.** Employee directory, leave requests, and policy lookup.
- **IT.** Tickets, service status, and knowledge base search.

Isolate each unit across four Azure boundaries:

- **Resource group.** Assign per-unit Azure role-based access control (RBAC) roles.
- **Azure Virtual Network.** Place each unit's MCP servers in a dedicated virtual network peered to the platform virtual network.
- **Managed identity.** Assign [[cap:managed-identities-uami]] with least-privilege access to unit data.
- **Telemetry.** Route logs to one central [[svc:log-analytics]] workspace.

Enforce shared authentication and logging standards across all units.

## Tenant-based isolation

Isolate multi-tenant SaaS and strict data residency deployments by customer or environment, such as development, staging, and production.

Choose between two models:

- **Separate Azure subscriptions per tenant.** Give each tenant a subscription for full resource, network, and billing isolation, with higher cost and operational overhead.
- **Shared infrastructure with data isolation.** Run shared MCP servers and enforce tenant boundaries in application and data tiers. Validate the tenant `tid` claim on every request. Enforce per-item authorization in data access code. Scope managed identities to tenant resources.

## Internal MCP catalog

Use an internal catalog so developers and agents discover only reviewed MCP servers:

- **Azure API Center.** Store metadata, ownership, versioning, and lifecycle for remote and local MCP servers with [[cap:api-center-mcp-registry]]. Connect Foundry developers with [[cap:foundry-private-tool-catalog]].
- **Custom catalog.** Build one only if API Center lacks your metadata schema or approval workflow. You own its build and maintenance.

Block unapproved Foundry MCP endpoints with [[cap:azure-policy-foundry-mcp-tools]]. On selected hosting types, apply [[cap:azure-policy-deny]]. Policy aliases and Azure Resource Graph cannot see Azure Functions MCP bindings. Resource Graph cannot list API Management MCP APIs. Inventory both separately.

## Azure managed MCP building blocks

Three managed Azure options reduce custom MCP server code.

### Microsoft Foundry Toolboxes

[[cap:foundry-toolboxes]] groups versioned tools behind one centrally authenticated MCP endpoint for prompt agents. In `azure-ai-projects` 2.3.0 and later, toolbox methods moved to `.toolboxes` and no longer need `allow_preview=True` on `AIProjectClient`.

Toolboxes support [[cap:foundry-mcp-tasks]] and [[cap:foundry-toolboxes-preview]].

!!! warning "Empty allowed_tools permits every tool"

    Set an explicit `allowed_tools` list. In [[cap:foundry-mcp-tool]], `[]` permits every tool on the MCP server, not zero tools.

### Microsoft Foundry browser automation

[[cap:foundry-browser-automation]] runs browser workflows through Azure Playwright Workspaces. Record sessions with [[cap:foundry-browser-session-recordings]]. Other options include [[cap:foundry-browser-vnet-injection]] and [[cap:foundry-browser-preview-features]].

Validate the isolation boundary and target sites first. Enable opt-in "Run JavaScript or Playwright code" tools only for reviewed scenarios.

### Azure MCP Server

[[cap:azure-mcp-server-3]] exposes Azure service operations over MCP. Version 1.0.0 shipped on 2025-10-28. Stable 3.0.0 shipped on 2026-10-12.

!!! warning "Pin stable versions and scope exposed tools"

    Pin `@azure/mcp` to a 3.0 or later stable version in automation and developer configurations. The npm `latest` tag resolves to a 4.0 beta, not the 3.0 stable line. The "more than 500 tools" claim holds only for 4.0 beta with `--mode all`. Guide maintainers measured 577 tools over stdio `tools/list` in `4.0.0-beta.9` on 2026-11-26, compared to 410 in `3.0.0` `--mode all` and 69 in `3.0.0` default mode.

Limit `azmcp server start` to required tools:

- Keep the default `--mode namespace`, or set `--mode` to `consolidated`, `single`, or `all` to control tool granularity.
- Repeat `--namespace <name>` to expose only specific Azure namespaces.
- Repeat `--tool <name>` to expose only named tools. It forces `all` mode. Do not combine it with `--namespace`.
- Add `--read-only` when callers do not need write access.
- Never pass `--dangerously-disable-http-incoming-auth`, `--dangerously-disable-elicitation`, or `--dangerously-disable-ssrf-protections-by-namespace` in production.

## Architecture checklist

Verify these controls before rollout:

- [ ] Route production MCP traffic through high-availability [[svc:apim]] or [[svc:ai-gateway]].
- [ ] Isolate business-unit MCP servers by resource group, virtual network subnet, and user-assigned managed identity.
- [ ] Register all approved remote and local MCP servers in [[svc:api-center]] before agent access.
- [ ] Set explicit `allowed_tools` lists on Foundry MCP tools and disable unreviewed browser code execution.
- [ ] Pin Azure MCP Server to a stable 3.0 or later release and scope tools with `--namespace`, `--tool`, or `--read-only`.

## Related risks and next steps

Related risks: [[risk:MCP02]], [[risk:MCP04]], [[risk:MCP05]], [[risk:MCP07]], [[risk:MCP09]]

Continue to [Identity and governance for enterprise MCP](identity-and-governance.md), or return to [Enterprise patterns](../enterprise-patterns.md).
