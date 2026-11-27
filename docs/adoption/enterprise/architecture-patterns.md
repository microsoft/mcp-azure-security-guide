---
summary: "Choose a gateway topology, isolate business units and tenants, and adopt managed Azure building blocks for MCP servers."
eyebrow: "Adoption · Operate"
icon: sitemap
journey: operate
---

# Emerging enterprise adoption patterns

<!-- guide:journey -->

**Who this is for.** Cloud architects and platform leads use this page to choose a gateway topology, isolate business units or tenants, and evaluate managed Azure MCP building blocks.

## Centralized MCP gateway

A centralized gateway gives every MCP client a single entry point for authentication, authorization, rate limiting, monitoring, and policy enforcement.

| Component | Azure service | Role |
|---|---|---|
| Gateway | [[svc:apim]] or [[svc:ai-gateway]] | Route MCP requests, validate tokens, and enforce rate limits |
| Identity | [[svc:entra-id]] | Authenticate callers and issue audience-scoped tokens |
| Registry | [[svc:api-center]] | Catalog approved remote and local MCP servers |
| Monitoring | [[svc:app-insights]] | Track tool usage, errors, and latency |
| Network | [[svc:azure-firewall]] and [[svc:virtual-network]] | Restrict egress and block unauthorized destinations |

Choose from four gateway options on Azure:

- **Azure API Management.** Proxy existing remote MCP servers with [[cap:apim-mcp-passthrough]], or expose REST APIs as MCP tools with [[cap:apim-rest-to-mcp]].
- **Azure AI Gateway.** Route and govern MCP servers with [[cap:ai-gateway-mcp]], and enforce per-server tool allowlists and blocklists with [[cap:ai-gateway-tool-controls]].
- **Application Gateway for Containers.** Route Kubernetes-hosted MCP servers with [[cap:app-gateway-containers-mcp]].
- **Microsoft Foundry bring-your-own gateway.** Connect your existing gateway to Microsoft Foundry agents with [[cap:foundry-byo-mcp-gateway]].

!!! warning "API Management policy and workspace limits"

    API Management applies MCP policies to every tool on a server, not to individual tools. API Management workspaces do not support MCP capabilities. Use [[svc:ai-gateway]] when you need gateway-enforced per-tool allowlists or blocklists, and always enforce tool-level authorization in your MCP server code.

Deploy the gateway for high availability so it does not become a single point of failure. Keep inbound policies lightweight to limit request latency.

## Scoped MCP servers by business unit

Each department or business unit deploys its own MCP servers with domain-specific tools. Teams ship on their own schedule while central security policies limit the impact of a compromised MCP server.

Common domain boundaries separate tools by department:

- **Sales.** Read-only CRM queries on one MCP server, and opportunity updates behind human approval on a separate writer server.
- **Finance.** Expense report lookup, budget queries, and gated invoice generation.
- **HR.** Employee directory queries, leave requests, and policy document retrieval.
- **IT.** Ticket creation, service status checks, and knowledge base search.

Isolate each business unit deployment across four Azure boundaries:

- **Resource group.** Assign dedicated Azure role-based access control (RBAC) roles per unit.
- **Azure Virtual Network.** Place each unit's MCP servers in a dedicated virtual network peered to the shared platform virtual network.
- **Managed identity.** Assign [[cap:managed-identities-uami]] with least-privilege access to that unit's data stores.
- **Telemetry.** Route logs to a central [[svc:log-analytics]] workspace for cross-unit visibility.

Enforce shared authentication and logging standards across units so federated ownership does not fragment your security posture.

## Tenant-based isolation

Multi-tenant SaaS providers and organizations with strict data residency requirements isolate MCP deployments by customer or by environment, such as development, staging, and production.

Choose between two isolation models:

- **Separate Azure subscriptions per tenant.** Give each tenant its own subscription for full resource, network, and billing isolation. Expect higher cost and operational overhead.
- **Shared infrastructure with data isolation.** Run a shared MCP server farm and enforce tenant boundaries in your application and data tiers. Validate the tenant `tid` claim on every request, enforce per-item authorization in your data access code, and scope managed identities to tenant resources.

## Internal MCP catalog

An internal catalog is a vetted directory of approved MCP servers so developers and agents discover only reviewed tools. Build your internal catalog with one of two options:

- **Azure API Center.** Store metadata, ownership, versioning, and lifecycle status for remote and local MCP servers with [[cap:api-center-mcp-registry]]. Connect Foundry developers to approved servers with [[cap:foundry-private-tool-catalog]].
- **Custom catalog.** Build a custom registry only when you need metadata schemas or approval workflows that API Center does not support. You take on ongoing engineering and maintenance work.

Pair the catalog with [[cap:azure-policy-foundry-mcp-tools]] and [[cap:azure-policy-deny]] to block unapproved MCP endpoints in Foundry agents and selected hosting types. Policy aliases and Azure Resource Graph cannot see Azure Functions MCP bindings, and Resource Graph cannot list API Management MCP APIs, so inventory both separately.

## Azure managed MCP building blocks

Microsoft provides three managed building blocks that reduce the custom MCP server code you maintain at scale.

### Microsoft Foundry Toolboxes

Use [[cap:foundry-toolboxes]] to group versioned tools behind one MCP endpoint with central authentication for prompt agents. In `azure-ai-projects` 2.3.0 and later, toolbox methods moved to `.toolboxes` and no longer require `allow_preview=True` on `AIProjectClient`.

Toolboxes also support [[cap:foundry-mcp-tasks]] and [[cap:foundry-toolboxes-preview]].

!!! warning "Empty allowed_tools permits every tool"

    When you configure [[cap:foundry-mcp-tool]] in Foundry, an empty `allowed_tools` list (`[]`) permits every tool on the MCP server, not zero tools. Always specify an explicit list of approved tool names.

### Microsoft Foundry browser automation

Run browser workflows through Azure Playwright Workspaces with [[cap:foundry-browser-automation]] and [[cap:foundry-browser-session-recordings]]. Other browser capabilities cover [[cap:foundry-browser-vnet-injection]] and [[cap:foundry-browser-preview-features]].

Enable the opt-in "Run JavaScript or Playwright code" tools only for reviewed scenarios where you have validated the isolation boundary and target sites.

### Azure MCP Server

Expose Azure service operations over MCP with [[cap:azure-mcp-server-3]]. Version 1.0.0 shipped on 2025-10-28, and the current stable release line is 3.0.0, released on 2026-10-12.

!!! warning "Pin stable versions and scope exposed tools"

    The npm `latest` tag for `@azure/mcp` resolves to a 4.0 beta release, not the 3.0 stable line. Pin `@azure/mcp` to a specific 3.0 or later stable version in automation and developer configurations. The "more than 500 tools" figure holds only for the 4.0 beta running with `--mode all`. The guide maintainers measured 577 tools over stdio `tools/list` with `4.0.0-beta.9` on 2026-11-26, compared to 410 tools in `3.0.0` `--mode all` and 69 tools in `3.0.0` default mode.

Restrict the tools exposed by `azmcp server start` to the smallest set each caller needs:

- Keep the default `--mode namespace`, or pass `consolidated`, `single`, or `all` with `--mode` to control how tightly tools are grouped.
- Repeat `--namespace <name>` to expose only specific Azure service namespaces.
- Repeat `--tool <name>` to expose only named tools. This flag forces `all` mode and cannot be combined with `--namespace`.
- Add `--read-only` whenever the caller does not need write operations.
- Never pass `--dangerously-disable-http-incoming-auth`, `--dangerously-disable-elicitation`, or `--dangerously-disable-ssrf-protections-by-namespace` in production.

## Architecture checklist

Verify these architecture controls before production rollout:

- [ ] Route production MCP traffic through a high-availability [[svc:apim]] or [[svc:ai-gateway]] deployment.
- [ ] Isolate business-unit MCP servers in separate resource groups, virtual network subnets, and user-assigned managed identities.
- [ ] Register every approved remote and local MCP server in [[svc:api-center]] before granting agent access.
- [ ] Set explicit `allowed_tools` lists on Foundry MCP tools, and keep browser automation code execution disabled unless reviewed.
- [ ] Pin Azure MCP Server to a stable 3.0 or later release, and scope tools with `--namespace`, `--tool`, or `--read-only`.

## Related risks and next steps

Related risks: [[risk:MCP02]] [[risk:MCP04]] [[risk:MCP05]] [[risk:MCP07]] [[risk:MCP09]]

Return to the [Enterprise patterns overview](../enterprise-patterns.md), or continue to [Identity and governance for enterprise MCP](identity-and-governance.md).
