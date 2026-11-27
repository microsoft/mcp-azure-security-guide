---
summary: "Choose a transport, Azure host, and gateway for remote Model Context Protocol (MCP) servers under specification 2026-07-28."
eyebrow: "Adoption · Deploy"
icon: "server-network"
journey: deploy
---

# Deployment architecture for MCP servers {#deployment-patterns-for-mcp-servers}

<!-- guide:journey -->

**Who this is for.** You architect or operate MCP servers on Microsoft Azure. Pick a transport, plan 2026-07-28 gateways, and choose an Azure host with verified authentication and policy controls.

## Overview

Deploy remote MCP servers over Streamable HTTP for production workloads that access network APIs or organizational data. Front them with an Azure gateway and authenticate callers with Microsoft Entra ID. Log traffic to Azure Monitor Application Insights and Azure Monitor Log Analytics. Reserve local `stdio` servers for prototyping or workstation tasks that do not access organizational data.

See [Enterprise patterns and lessons learned](enterprise-patterns.md) for governance, registries, and identity lifecycles.

## Transport comparison {#transport-comparison-stdio-vs-http}

MCP specification 2026-07-28 defines `stdio` for local processes and stateless [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) for remote servers. Specification 2025-03-26 deprecated HTTP plus Server-Sent Events. Specification Enhancement Proposal (SEP) SEP-2596 reached Final on 2026-05-18 and makes HTTP plus Server-Sent Events eligible for removal. Do not use it for new deployments.

| Aspect | stdio (local) | Streamable HTTP (remote) |
|---|---|---|
| Deployment | Local process on a workstation | Centralized Azure service |
| Authentication | Static keys or local tokens | Entra ID and OAuth 2.1 |
| Identity | No user attribution by default | User, workload, and device context |
| Policy enforcement | Per workstation or Windows containment | Centralized at the gateway |
| Monitoring | Local logs only | Application Insights and Log Analytics |
| Credential management | Manual rotation per host | Managed identities for Azure resources |
| Governance | Unvetted user-installed packages | Approved catalog in Azure API Center |
| Primary use | Prototyping and local file tasks | Production APIs and organizational data |

### stdio challenges in enterprise

Uncontained local `stdio` servers create five risks:

- **Credential sprawl.** Local config files store static API keys or personal access tokens. In March 2026, [GitGuardian's State of Secrets Sprawl 2026](https://blog.gitguardian.com/the-state-of-secrets-sprawl-2026/) reported 24,008 unique secrets in MCP-related config files on public GitHub. Of those, 2,117 remained valid. See [[risk:MCP01]].
- **No user attribution.** Local processes rarely link calls to an Entra ID user or managed device. See [[risk:MCP07]].
- **Policy bypass.** Workstations cannot enforce central rate limits, access rules, or data boundaries. See [[risk:MCP07]].
- **Limited visibility.** Standard `stdio` servers send no audit trail to Log Analytics. See [[risk:MCP08]].
- **Supply chain risk.** Developers run unvetted packages through `npx`, `uvx`, or local containers. See [[risk:MCP04]].

Windows 11 containment runs local MSIX-packaged `.exe` servers in a separate Windows agent session and agent user account. Unpackaged `.mcpb` bundles and remote servers cannot run contained. User file access needs a per-host grant, though contained servers can still reach the internet.

[[cap:windows-mcp-containment]]

!!! warning "Do not weaken Windows containment in production"

    Never enable **Reduce protections for agent connectors** under **Settings > System > Advanced > AI components** on production devices. That testing setting grants local servers broader device access and privileges.

### When to use each transport

Use `stdio` only for these cases:

- Prototyping and local learning without organizational credentials.
- Local filesystem or IDE tasks with no network calls.
- Personal tools with no organizational data.

Use stateless Streamable HTTP for these production workloads:

- Network API access and multi-user workflows.
- Servers that read or write organizational data.
- Workloads under audit, compliance, or Entra ID Conditional Access.

## Remote MCP architecture

Front remote MCP servers with an Azure gateway that validates Entra ID tokens, enforces rate limits, and logs traffic. Backend hosts reach downstream Azure services with managed identities.

<!-- guide:diagram deployment-remote -->

Three Azure gateways support MCP:

- **Azure API Management.** Supports MCP on Developer, Basic, Standard, Premium, v2 tiers, and the self-hosted gateway.
    - [[cap:apim-rest-to-mcp]]
    - [[cap:apim-mcp-passthrough]]
- **Azure AI Gateway.** Uses a separate resource type (`Microsoft.ApiManagement/aigateways`) for AI and MCP traffic.
    - [[cap:ai-gateway-mcp]]
    - [[cap:ai-gateway-mcp-2026-07-28]]
    - [[cap:ai-gateway-tool-controls]]
- **Application Gateway for Containers.** Routes Kubernetes MCP traffic through the `MCPRoute` API (`alb.networking.azure.io/v1alpha1`).
    - [[cap:app-gateway-containers-mcp]]

!!! warning "Azure API Management MCP limits"

    Check these [[svc:apim]] limits:

    - REST API mode exposes tools only, with no resources or prompts. MCP passthrough exposes tools and resources, not prompts.
    - Workspaces and the Consumption tier do not support MCP.
    - Policies apply server-wide, not per tool.
    - Do not read `context.Response.Body` in MCP-scope policies, or streaming breaks. Set **Frontend Response** payload bytes to log to `0` at global diagnostic scope.
    - Built-in `cache-lookup` and `cache-store` policies cache HTTP `GET` requests only, not MCP `POST` calls.

    Use [[svc:ai-gateway]] for gateway-enforced per-server tool allowlists, blocklists, or `accessState` controls. Do not front servers that expose MCP prompts with API Management because neither mode forwards prompts. Azure Functions hosts prompts through [[cap:functions-mcp-prompt-trigger]]. For a non-Microsoft open-source example, [Docker MCP Gateway interceptors](https://github.com/docker/mcp-gateway/blob/main/examples/interceptors/README.md) filter per-tool `before` and `after` requests.

### Key benefits

A remote gateway architecture delivers five controls:

| Benefit | How the remote architecture delivers it |
|---|---|
| Identity-based access | Entra ID OAuth tokens under Conditional Access instead of static keys |
| Centralized policy | Gateway rate limits, token checks, and tool lists |
| Centralized visibility | Gateways and hosts log calls to Application Insights and Log Analytics |
| Server governance | Approved catalog in [[cap:api-center-mcp-registry]] |
| Operational control | Automated pipelines and staged rollouts |

## Stateless MCP 2026-07-28 impact on gateways and hosts

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 removes protocol sessions, `Mcp-Session-Id`, and `initialize` (SEP-2567, SEP-2575). Every request carries `_meta["io.modelcontextprotocol/protocolVersion"]` and `_meta["io.modelcontextprotocol/clientCapabilities"]`. Requests that omit either key return HTTP `400` and JSON-RPC error `-32602`. See [What's new](../whats-new.md).

Design gateways, load balancers, and hosts for five stateless behaviors:

- **Scale out without session affinity.** Core requests carry no session, so load balancers distribute traffic across stateless replicas. The Beta Tasks extension is an exception. It sets `Mcp-Name` to `taskId` and typically needs affinity or shared state.
- **Route `server/discover`.** Servers must implement [`server/discover`](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) for version and capability queries, though clients may skip it.
- **Return HTTP `405` on `GET` and `DELETE`.** For older clients, servers should return `405 Method Not Allowed` on `GET` and `DELETE` requests to the MCP endpoint. Servers should also ignore `Mcp-Session-Id` and `Last-Event-ID` and never mint or echo session IDs.
- **Set idle timeouts for `subscriptions/listen`.** Resource subscriptions hold a long-lived `POST` stream. Set idle timeouts above your keep-alive interval. The specification encourages Server-Sent Events comment keep-alives and recommends `X-Accel-Buffering: no` so proxies do not buffer events.
- **Plan for retries without stream resumability.** Specification 2026-07-28 removes stream resumability. A dropped stream loses the in-flight request, so clients must send a new request with a new request ID. Make write tools idempotent.

Verify each Azure service's 2026-07-28 readiness:

| Service | 2026-07-28 readiness | Verified notes |
|---|---|---|
| [[svc:ai-gateway]] | [[status:ai-gateway-mcp-2026-07-28]] | Supports stateless 2026-07-28 requests. Rejects 2026-07-28 calls without a required header or `params._meta` with HTTP `400` and `-32602`. |
| [[svc:apim]] | [[status:apim-mcp-2026-07-28]] | No Microsoft Learn page documents 2026-07-28, `Mcp-Method`, `Mcp-Name`, or `server/discover`. Passthrough requires backend MCP 2025-06-18 or later. |
| [[svc:functions]] | [[status:functions-mcp-2026-07-28]] | Open [issue #290](https://github.com/Azure/azure-functions-mcp-extension/issues/290) reports the extension still uses `initialize` and `Mcp-Session-Id`. Self-hosted SDK servers [[status:functions-mcp-self-hosted]] require stateless Streamable HTTP, but that requirement does not confirm 2026-07-28 support. |
| [[svc:container-apps]] | [[status:container-apps-mcp-2026-07-28]] | Dynamic sessions documentation reports protocol 2025-03-26 with `initialize`, and Container Apps authentication documentation lists `Mcp-Session-Id` for CORS. Custom containers depend on your packaged MCP SDK. |
| [[svc:app-service]] | [[status:app-service-mcp-2026-07-28]] | Built-in MCP lists Streamable HTTP but does not confirm stateless 2026-07-28 behavior. |
| [[svc:foundry]] | [[status:foundry-mcp-2026-07-28]] | No Microsoft Learn page confirms 2026-07-28, though Microsoft Foundry requires stateless hosted local MCP servers. |

## Azure deployment patterns

Choose the hosting and topology pattern that fits your authentication, isolation, and scaling needs.

### Single remote MCP server and Azure host authentication

Host one MCP server behind a gateway. Use [[cap:managed-identities-uami]] for downstream Azure access and Application Insights for telemetry.

#### Azure Functions

Point clients at the `/runtime/webhooks/mcp` Streamable HTTP endpoint, not the legacy `/runtime/webhooks/mcp/sse` endpoint. By default, `extensions.mcp.system.webhookAuthorizationLevel` is `System` and requires the `mcp_extension` system key. Send the key in the `x-functions-key` header, not the `code` query string, because query strings can leak into logs.

Switch from system keys to OAuth with these steps:

1. Enable App Service built-in authentication with Microsoft Entra ID.
2. Set **Restrict access** to **Require authentication** and return HTTP `401` for unauthenticated calls.
3. Set `extensions.mcp.system.webhookAuthorizationLevel` to `Anonymous` in `host.json`.
4. Set the `WEBSITE_AUTH_PRM_DEFAULT_WITH_SCOPES` application setting to comma-separated scopes, such as `api://<client-id>/user_impersonation`.

Built-in authorization grants server-level access only. Keep `extensions.mcp.encryptClientState` at `true` in `host.json` outside debugging. Azure Functions supports these MCP capabilities:

- [[cap:functions-mcp-tool-trigger]]
- [[cap:functions-mcp-resource-trigger]]
- [[cap:functions-mcp-prompt-trigger]]
- [[cap:functions-mcp-self-hosted]]
- [[cap:functions-mcp-auth-prm]]

#### Azure Container Apps

Custom containers run any MCP SDK over Streamable HTTP. Built-in authentication (EasyAuth) omits RFC 9728 Protected Resource Metadata (PRM), tracked in open [issue #1736](https://github.com/microsoft/azure-container-apps/issues/1736). No official Microsoft Learn workaround exists, though issue comments describe two options. You can serve `/.well-known/oauth-protected-resource` from app code and list it in `excludedPaths`. Alternatively, set `AllowAnonymous` and send HTTP `401` from app code because the built-in `401` omits `resource_metadata`.

API Management in front of the app relies on API Management PRM samples, not a documented Container Apps pattern. For dynamic sessions, set `isMCPServerApiKeyDisabled=true` to require Entra ID tokens with audience `https://dynamicsessions.io` and the **Azure ContainerApps Session Executor** role. Container Apps has these MCP statuses:

- [[cap:container-apps-easyauth-prm]]
- [[cap:container-apps-dynamic-sessions-mcp]]

#### Azure App Service

App Service exposes an OpenAPI 3.0.x REST API as one tools-only Streamable HTTP MCP server per app and publishes `/.well-known/oauth-protected-resource`. Enforce route authorization in your app alongside built-in MCP authorization. App Service supports these MCP capabilities:

- [[cap:app-service-built-in-mcp]]
- [[cap:app-service-mcp-auth-prm]]

### Centralized gateway with multiple servers

Route domain MCP servers, such as sales, finance, and HR, through one gateway. Centralize Entra ID JWT validation, rate limiting, and Log Analytics diagnostics so clients call one governed gateway instead of backend URLs. See [Architecture patterns](enterprise/architecture-patterns.md).

### Multi-tenant deployment

Isolate tenant data with two topologies:

- **Separate subscriptions.** Deploy dedicated infrastructure per tenant when compliance requires strict isolation and separate billing.
- **Shared infrastructure.** Run shared stateless replicas with tenant-aware routing, per-request JWT `tid` validation, database row-level security, tenant-scoped managed identities, and cross-tenant monitoring.

## Operational considerations

Plan for five production tradeoffs:

| Consideration | Impact | Mitigation |
|---|---|---|
| Infrastructure operations | Gateways, certificates, and scaling add maintenance | Start with managed services: [[svc:ai-gateway]], [[svc:container-apps]], or [[svc:functions]] |
| Multi-tenant isolation | Risk of confused deputy calls or cross-user data leakage | Use On-Behalf-Of OAuth with [[svc:entra-id]], row-level security, and principal-bound opaque state handles ([[risk:MCP10]]) |
| Versioning and rollouts | Breaking tool changes affect every connected agent | Use staged deployments, semantic tool versions, and `server/discover` |
| Discovery | Agents cannot find approved endpoints safely | Catalog approved endpoints in [[cap:api-center-mcp-registry]] ([[risk:MCP09]]) |
| Network latency | Remote hops add latency over local `stdio` | Design coarse-grained tools, deploy regionally, and avoid unsafe gateway caching |

## Summary

Complete this checklist before production deployment:

- [ ] Deploy remote MCP servers on stateless Streamable HTTP, not `stdio` or deprecated HTTP plus Server-Sent Events.
- [ ] Front servers with [[svc:ai-gateway]] or [[svc:apim]] within each gateway's documented MCP limits.
- [ ] Verify 2026-07-28 readiness, including `server/discover`, HTTP `405` on `GET` and `DELETE`, and retry idempotency.
- [ ] Disable static pool keys on Container Apps dynamic sessions and replace Functions `mcp_extension` keys with Entra ID OAuth where supported.
- [ ] Address the Container Apps EasyAuth PRM gap before you expose Container Apps directly to OAuth MCP clients.
- [ ] Register approved servers in [[svc:api-center]] and ship read-only tools before write operations.
- [ ] Keep Windows testing settings disabled on production workstations if you approve any local MSIX-packaged `stdio` server.

## Related security topics

Review these OWASP MCP Top 10, 2025 edition risks:

- [[risk:MCP01]] for credential storage, managed identities, and secret hygiene.
- [[risk:MCP02]] for gateway tool allowlists and least-privilege scopes.
- [[risk:MCP04]] for registry governance and supply-chain verification.
- [[risk:MCP07]] for Entra ID authentication, PRM, and token validation.
- [[risk:MCP08]] for Application Insights and Log Analytics audit trails.
- [[risk:MCP09]] to prevent shadow MCP servers with API Center and Azure Policy.
- [[risk:MCP10]] for multi-tenant isolation and opaque state handles.

## Next steps

Next, plan organizational governance and identity controls in [Enterprise patterns](enterprise-patterns.md).

Use these guides for related tasks:

- Design tools and input validation in [Development best practices](development-best-practices.md).
- Plan protocol upgrades and deprecations in [Migration guidance](migration-guidance.md).
- Set MCP extension policies in [Extensions governance](extensions-governance.md).
- Audit your architecture against the [OWASP MCP Top 10](../mcp/index.md).

