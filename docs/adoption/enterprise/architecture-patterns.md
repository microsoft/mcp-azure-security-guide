---
summary: "Architectural patterns and managed Azure building blocks for operating MCP servers across business units and tenants."
eyebrow: "Adoption · Operate"
icon: sitemap
journey: operate
---

# Emerging enterprise adoption patterns

<!-- guide:journey -->

**Who this is for.** This page is for cloud architects and platform leads who need to choose a gateway topology, isolate business units or tenants, and adopt managed Azure MCP building blocks.

## Centralized MCP gateway

A centralized gateway gives every MCP client a single entry point for authentication, authorization, rate limiting, monitoring, and policy enforcement.

| Component | Azure service | Role |
|---|---|---|
| Gateway | [[svc:apim]] or [[svc:ai-gateway]] | Route MCP requests, validate tokens, and enforce rate limits |
| Identity | [[svc:entra-id]] | Authenticate callers and issue audience-scoped tokens |
| Registry | [[svc:api-center]] | Catalog approved remote and local MCP servers |
| Monitoring | [[svc:app-insights]] | Track tool usage, errors, and latency |
| Network | [[svc:azure-firewall]] and [[svc:virtual-network]] | Restrict egress and block unauthorized destinations |

On Azure, you have four gateway options:

- **Azure API Management:** Proxy existing remote MCP servers with [[cap:apim-mcp-passthrough]], or expose REST APIs as MCP tools with [[cap:apim-rest-to-mcp]].
- **Azure AI Gateway:** Route and govern MCP servers with [[cap:ai-gateway-mcp]], and enforce per-server tool lists with [[cap:ai-gateway-tool-controls]].
- **Application Gateway for Containers:** Route Kubernetes-hosted MCP servers with [[cap:app-gateway-containers-mcp]].
- **Microsoft Foundry bring-your-own gateway:** Connect your existing gateway to Foundry agents with [[cap:foundry-byo-mcp-gateway]].

!!! warning "API Management policy and workspace limits"

    In Azure API Management, MCP policies apply to all tools exposed on a server rather than individual tools, and MCP capabilities are not supported in API Management workspaces. Use [[svc:ai-gateway]] when you need gateway-enforced per-tool allowlists or blocklists, and always enforce tool-level authorization inside your MCP server code.

Deploy the gateway in a high-availability topology so it does not become a single point of failure, and keep inbound policies lightweight to limit request latency.

## Scoped MCP servers by business unit

Each department or business unit deploys its own MCP servers with domain-specific tools. Teams move at their own pace while central security policies limit the blast radius of a compromised server.

Example domain boundaries include:

- **Sales:** Read-only CRM queries on one server and opportunity updates with human approval on a separate writer server.
- **Finance:** Expense report lookup, budget queries, and gated invoice generation.
- **HR:** Employee directory queries, leave requests, and policy document retrieval.
- **IT:** Ticket creation, service status checks, and knowledge base search.

Isolate each business unit deployment in Azure:

- **Resource group:** Apply dedicated Azure role-based access control (RBAC) assignments.
- **Virtual network:** Place servers in a dedicated virtual network peered to the shared platform virtual network.
- **Managed identity:** Assign [[cap:managed-identities-uami]] with least-privilege permissions to that unit's data stores.
- **Telemetry:** Send logs to a central [[svc:log-analytics]] workspace for cross-unit visibility.

Enforce shared authentication and logging standards across units so federated ownership does not fragment your security posture.

## Tenant-based isolation

Multi-tenant SaaS providers and organizations with strict data residency requirements isolate MCP deployments by customer or environment (development, staging, and production).

Choose one of two isolation models:

1. **Separate Azure subscriptions per tenant:** Provides complete resource, network, and billing isolation. This model increases cost and operational overhead.
2. **Shared infrastructure with data isolation:** Runs a shared MCP server farm while enforcing tenant boundaries in application and data tiers. Validate the tenant claim (`tid`) on every request, enforce per-item authorization in your data access code, and scope managed identities to tenant resources.

## Internal MCP catalog

An internal catalog acts as a vetted directory of approved MCP servers so developers and agents discover only reviewed tools.

- **Azure API Center:** Store metadata, ownership, versioning, and lifecycle status for both remote and local MCP servers with [[cap:api-center-mcp-registry]]. Connect Microsoft Foundry developers to approved servers with [[cap:foundry-private-tool-catalog]].
- **Custom catalog:** Useful only when you require bespoke metadata schemas or custom approval workflows that API Center does not cover, at the cost of ongoing engineering maintenance.

Pair the catalog with enforcement controls such as [[cap:azure-policy-foundry-mcp-tools]] and [[cap:azure-policy-deny]] to block unapproved MCP endpoints in Foundry agents and selected hosting types, and pair the policies with inventory checks for Functions MCP bindings, which neither policy aliases nor Resource Graph can see, and for API Management MCP APIs, which Resource Graph cannot list.

## Azure managed MCP building blocks

Microsoft provides three managed building blocks that reduce the custom server code you maintain when you operate MCP at scale.

### Microsoft Foundry Toolboxes

Use [[cap:foundry-toolboxes]] to group versioned tools behind one unified MCP endpoint with central authentication for prompt agents. In `azure-ai-projects` 2.3.0 and later, toolbox methods moved to `.toolboxes` and no longer require the `allow_preview=True` flag on `AIProjectClient`.

Additional toolbox capabilities include [[cap:foundry-mcp-tasks]] and [[cap:foundry-toolboxes-preview]].

!!! warning "Empty allowed_tools permits every tool"

    When you configure [[cap:foundry-mcp-tool]] in Microsoft Foundry, an empty `allowed_tools` list (`[]`) allows every tool exposed by the MCP server, not zero tools. Always specify an explicit list of approved tool names.

### Microsoft Foundry browser automation

Run browser workflows through Azure Playwright Workspaces with [[cap:foundry-browser-automation]] and [[cap:foundry-browser-session-recordings]]. Additional browser features include [[cap:foundry-browser-vnet-injection]] and [[cap:foundry-browser-preview-features]].

Enable the opt-in "Run JavaScript or Playwright code" tools only for reviewed scenarios where you have validated the isolation boundary and target sites.

### Azure MCP Server

Expose Azure service operations over MCP with [[cap:azure-mcp-server-3]]. Version 1.0.0 shipped on 2025-10-28, and the current stable release line is 3.0.0, released on 2026-10-12.

!!! warning "Pin stable versions and scope exposed tools"

    The npm `latest` tag for `@azure/mcp` resolves to a 4.0 beta release, not the 3.0 stable line. Pin `@azure/mcp` to a specific 3.0 or later stable version in automation and developer configurations. The "more than 500 tools" figure holds only for the 4.0 beta running with `--mode all`. The guide maintainers measured 577 tools over stdio `tools/list` with `4.0.0-beta.9` on 2026-11-26, compared to 410 tools in `3.0.0` `--mode all` and 69 tools in `3.0.0` default mode.

Restrict the tools exposed by `azmcp server start` to the smallest set each caller needs:

- Use `--mode namespace` (the default), `consolidated`, `single`, or `all` based on how tightly you want to group tools.
- Repeat `--namespace <name>` to expose only specific Azure service namespaces.
- Repeat `--tool <name>` to expose only named tools (this forces `all` mode and cannot be combined with `--namespace`).
- Add `--read-only` whenever the caller does not need write operations.
- Never pass `--dangerously-disable-http-incoming-auth`, `--dangerously-disable-elicitation`, or `--dangerously-disable-ssrf-protections-by-namespace` in production.

## Architecture checklist

- [ ] Route production MCP traffic through a high-availability [[svc:apim]] or [[svc:ai-gateway]] deployment.
- [ ] Isolate business-unit MCP servers into separate resource groups, subnets, and user-assigned managed identities.
- [ ] Register every approved remote and local MCP server in [[svc:api-center]] before granting agent access.
- [ ] Specify explicit `allowed_tools` lists on Foundry MCP tools and keep Browser Automation code execution disabled unless reviewed.
- [ ] Pin Azure MCP Server to a stable 3.0 or later release and scope tools with `--namespace`, `--tool`, or `--read-only`.

## Related risks and next steps

Related risks: [[risk:MCP02]] [[risk:MCP04]] [[risk:MCP05]] [[risk:MCP07]] [[risk:MCP09]]

Return to the [Enterprise patterns overview](../enterprise-patterns.md), or continue to [Identity and governance for enterprise MCP](identity-and-governance.md).
