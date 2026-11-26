---
summary: "Choose a transport, Azure host, and gateway for remote Model Context Protocol (MCP) servers under specification 2026-07-28."
eyebrow: "Adoption · Deploy"
icon: "server-network"
journey: deploy
---

# Deployment architecture for MCP servers {#deployment-patterns-for-mcp-servers}

<!-- guide:journey -->

**Who this is for.** This page is for architects and platform engineers deploying Model Context Protocol (MCP) servers on Microsoft Azure. After reading it, you can choose between `stdio` and Streamable HTTP, plan for stateless gateways under MCP specification 2026-07-28, and select an Azure host with verified authentication and policy controls.

## Overview

Deploy remote MCP servers over Streamable HTTP for production workloads that touch network APIs or organizational data. Remote servers authenticate callers with Microsoft Entra ID, apply centralized policies through an Azure gateway, and send telemetry to Azure Monitor Application Insights and Azure Monitor Log Analytics. Reserve local `stdio` servers for prototyping or local workstation operations that do not access organizational data.

For organizational governance, registry design, and identity lifecycle patterns, see [Enterprise patterns and lessons learned](enterprise-patterns.md).

## Transport comparison {#transport-comparison-stdio-vs-http}

MCP specification 2026-07-28 defines two current transports: `stdio` for local processes and stateless [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) for remote servers. Legacy HTTP plus Server-Sent Events has been deprecated since 2025-03-26 and is eligible for removal under SEP-2596 (a Specification Enhancement Proposal), which reached Final on 2026-05-18. Do not adopt HTTP plus Server-Sent Events for new deployments.

| Aspect | stdio (local) | Streamable HTTP (remote) |
|---|---|---|
| Deployment | Local process on a workstation | Centralized Azure service |
| Authentication | Static keys or local tokens | Entra ID and OAuth 2.1 |
| Identity | No user attribution by default | User, workload, and device context |
| Policy enforcement | Per workstation or Windows containment | Centralized at the gateway |
| Monitoring | Local logs only | Application Insights and Log Analytics |
| Credential management | Manual rotation on each host | Managed identities for Azure resources |
| Governance | Users can install unvetted packages | Approved catalog in Azure API Center |
| Primary use | Prototyping and local file tasks | Production APIs and organizational data |

### stdio challenges in enterprise

Uncontained local `stdio` servers bypass enterprise controls in five ways:

- **Credential sprawl.** Developers store static API keys or personal access tokens in local config files. In March 2026, [GitGuardian's State of Secrets Sprawl 2026](https://blog.gitguardian.com/the-state-of-secrets-sprawl-2026/) reported 24,008 unique secrets in MCP-related config files on public GitHub, with 2,117 still valid. See [[risk:MCP01]].
- **No user attribution.** Local processes rarely link tool calls to an Entra ID user or managed device. See [[risk:MCP07]].
- **Policy bypass.** Workstations cannot enforce centralized rate limits, access rules, or data boundaries. See [[risk:MCP07]].
- **Limited visibility.** Standard `stdio` servers send no centralized audit trail to Log Analytics. See [[risk:MCP08]].
- **Supply chain risk.** Developers run unvetted packages through `npx`, `uvx`, or local containers. See [[risk:MCP04]].

On Windows 11 devices, on-device containment runs local MSIX-packaged `.exe` servers in a separate Windows agent session under a separate agent user account. Unpackaged `.mcpb` bundles and remote servers cannot run contained. User file access is granted per host, though contained servers can still reach the internet. Status: [[cap:windows-mcp-containment]].

!!! warning "Do not weaken Windows containment in production"

    Never enable **Reduce protections for agent connectors** under **Settings > System > Advanced > AI components** on production devices. That testing setting grants local MCP servers broader device access and privileges.

### When to use each transport

Use `stdio` only for these bounded scenarios:

- Prototyping and local learning without organizational credentials.
- Local filesystem or IDE operations that make no network calls.
- Personal tools that handle no organizational data.

Use stateless Streamable HTTP for these production scenarios:

- Network API access and multi-user workflows.
- Any server that reads or writes organizational data.
- Workloads subject to audit, compliance, or Entra ID Conditional Access.

## Remote MCP architecture

Place remote MCP servers behind a centralized Azure gateway. The gateway validates Entra ID tokens, enforces rate limits, logs tool traffic, and routes calls to backend hosts that use managed identities to reach downstream Azure services.

<!-- guide:diagram deployment-remote -->

Three Azure gateway options support MCP servers:

- **Azure API Management.** Available on Developer, Basic, Standard, Premium, v2 tiers, and the self-hosted gateway.
  - [[cap:apim-rest-to-mcp]]
  - [[cap:apim-mcp-passthrough]]
- **Azure AI Gateway.** A separate resource type (`Microsoft.ApiManagement/aigateways`) for AI and MCP traffic.
  - [[cap:ai-gateway-mcp]]
  - [[cap:ai-gateway-mcp-2026-07-28]]
  - [[cap:ai-gateway-tool-controls]]
- **Application Gateway for Containers.** Routes Kubernetes MCP traffic through the `MCPRoute` API (`alb.networking.azure.io/v1alpha1`).
  - [[cap:app-gateway-containers-mcp]]

!!! warning "Azure API Management MCP limits"

    Review these platform limits before choosing [[svc:apim]] for MCP traffic:

    - Exposing a REST API supports tools only, with no resources or prompts. Proxying an existing MCP server supports tools and resources, but not prompts.
    - MCP features are not supported in API Management workspaces. The Consumption tier is not among the supported tiers.
    - Policies apply to all tools on an MCP server, not per tool.
    - Do not read `context.Response.Body` in MCP-scope policies because it breaks streaming. Set **Frontend Response** payload bytes to log to `0` at global diagnostic scope.
    - Built-in `cache-lookup` and `cache-store` policies cache HTTP `GET` requests only, not MCP `POST` calls.

    Use [[svc:ai-gateway]] when you need gateway-enforced per-server tool allowlists, blocklists, or `accessState` controls. If your server exposes MCP prompts, do not front it with API Management, because neither mode forwards prompts. Functions hosts prompts through [[cap:functions-mcp-prompt-trigger]]. For self-hosted reference architectures outside Azure gateways, [Docker MCP Gateway interceptors](https://github.com/docker/mcp-gateway/blob/main/examples/interceptors/README.md) (open source, non-Microsoft) illustrate per-tool `before` and `after` request filtering.

### Key benefits

A remote gateway architecture delivers five operational controls:

| Benefit | How the remote architecture delivers it |
|---|---|
| Identity-based access | Entra ID issues OAuth tokens under Conditional Access policies instead of static keys |
| Centralized policy | Gateways enforce rate limits, token checks, and tool lists |
| Centralized visibility | Gateways and hosts log calls to Application Insights and Log Analytics |
| Server governance | Approved endpoints are cataloged in [[cap:api-center-mcp-registry]] |
| Operational control | Teams ship updates through automated pipelines and staged rollouts |

## Stateless MCP 2026-07-28 impact on gateways and hosts

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 removes protocol-level sessions, the `Mcp-Session-Id` header, and the `initialize` handshake (SEP-2567, SEP-2575). Every request carries `_meta["io.modelcontextprotocol/protocolVersion"]` and `_meta["io.modelcontextprotocol/clientCapabilities"]`, and missing either returns HTTP `400` with JSON-RPC error `-32602`. See [What's new](../whats-new.md) for the full release summary.

Design your Azure gateways, load balancers, and hosts for five stateless behaviors:

- **Scale out without session affinity.** Core MCP requests carry no protocol session, so load balancers can distribute traffic across stateless replicas. The Beta Tasks extension is an exception because it routes by `Mcp-Name` set to `taskId`, which typically requires affinity or shared backing state.
- **Route `server/discover`.** Servers must implement [`server/discover`](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) so clients can query supported versions and capabilities, though clients may skip it.
- **Return HTTP `405` on `GET` and `DELETE`.** For backward compatibility with older clients, servers should return `405 Method Not Allowed` on `GET` and `DELETE` requests to the MCP endpoint, ignore `Mcp-Session-Id` and `Last-Event-ID`, and never mint or echo session IDs.
- **Set idle timeouts for `subscriptions/listen`.** Resource subscriptions use a long-lived `POST` response stream. Set gateway and load balancer idle timeouts longer than your keep-alive interval. Servers are encouraged to send SSE comment keep-alives and should emit `X-Accel-Buffering: no` so proxies do not buffer events.
- **Plan for retries without stream resumability.** Stream resumability is removed in 2026-07-28. When a stream drops, the in-flight request is lost, and clients must re-issue it as a new request with a new request ID. Make write tools idempotent.

Check the verified 2026-07-28 readiness of each Azure service before assuming native protocol support:

| Service | 2026-07-28 readiness | Verified notes |
|---|---|---|
| [[svc:ai-gateway]] | [[status:ai-gateway-mcp-2026-07-28]] | Supports 2026-07-28 stateless requests. Rejects a 2026-07-28 request that lacks a required header or `params._meta` with HTTP `400` and `-32602`. |
| [[svc:apim]] | [[status:apim-mcp-2026-07-28]] | No Microsoft Learn page documents 2026-07-28, `Mcp-Method`, `Mcp-Name`, or `server/discover`. Passthrough requires backend MCP 2025-06-18 or later. |
| [[svc:functions]] | [[status:functions-mcp-2026-07-28]] | Open [issue #290](https://github.com/Azure/azure-functions-mcp-extension/issues/290) reports that the Functions MCP extension still uses `initialize` and `Mcp-Session-Id`. Self-hosted SDK servers ([[status:functions-mcp-self-hosted]]) require stateless Streamable HTTP, which does not confirm 2026-07-28 support. |
| [[svc:container-apps]] | [[status:container-apps-mcp-2026-07-28]] | Dynamic sessions documentation reports protocol 2025-03-26 with `initialize`, and the Container Apps authentication page lists `Mcp-Session-Id` for CORS. A custom container runs whatever MCP SDK you package, so 2026-07-28 support depends on that SDK. |
| [[svc:app-service]] | [[status:app-service-mcp-2026-07-28]] | Built-in MCP lists Streamable HTTP without confirming 2026-07-28 stateless behavior. |
| [[svc:foundry]] | [[status:foundry-mcp-2026-07-28]] | No Microsoft Learn page confirms 2026-07-28, though Microsoft Foundry requires hosted local MCP servers to be stateless. |

## Azure deployment patterns

Choose the hosting and topology pattern that matches your authentication, isolation, and scaling needs.

### Single remote MCP server and Azure host authentication

Host a single MCP server behind a gateway. Use [[cap:managed-identities-uami]] for downstream Azure access and Application Insights for telemetry. Authentication behavior differs across Azure compute hosts:

- **Azure Functions.** The Streamable HTTP endpoint is `/runtime/webhooks/mcp`. Point clients at `/runtime/webhooks/mcp` only, not the legacy `/runtime/webhooks/mcp/sse` endpoint. By default, `extensions.mcp.system.webhookAuthorizationLevel` is `System`, so clients must send the `mcp_extension` system key in the `x-functions-key` header or the `code` query string. Send it in the header, because a key in a query string can leak into logs. To configure OAuth access instead of system keys, complete these steps:

    1. Turn on App Service built-in authentication with Microsoft Entra ID, set **Restrict access** to **Require authentication**, and return HTTP `401` for unauthenticated requests.
    2. Set `extensions.mcp.system.webhookAuthorizationLevel` to `Anonymous` in `host.json`.
    3. Set the `WEBSITE_AUTH_PRM_DEFAULT_WITH_SCOPES` application setting to a comma-separated list of scopes, such as `api://<client-id>/user_impersonation`.

    Built-in authorization grants server-level access only. Keep `extensions.mcp.encryptClientState` at `true` in `host.json` outside debugging. Azure Functions provides these MCP capabilities:

    - [[cap:functions-mcp-tool-trigger]]
    - [[cap:functions-mcp-resource-trigger]]
    - [[cap:functions-mcp-prompt-trigger]]
    - [[cap:functions-mcp-self-hosted]]
    - [[cap:functions-mcp-auth-prm]]
- **Azure Container Apps.** Custom containers run any MCP SDK over Streamable HTTP. Built-in authentication (EasyAuth) does not emit RFC 9728 Protected Resource Metadata (PRM), tracked in open [issue #1736](https://github.com/microsoft/azure-container-apps/issues/1736). No official Microsoft Learn workaround exists. Issue comments describe two workarounds. Serve `/.well-known/oauth-protected-resource` from app code and list it in `excludedPaths`, or set `AllowAnonymous` and send the `401` from the app, because the built-in `401` lacks `resource_metadata`. Fronting the app with API Management relies on API Management's Protected Resource Metadata samples rather than a documented Container Apps pattern. For dynamic sessions, set `isMCPServerApiKeyDisabled=true` to require Entra ID tokens with audience `https://dynamicsessions.io` and the **Azure ContainerApps Session Executor** role.
  - [[cap:container-apps-easyauth-prm]]
  - [[cap:container-apps-dynamic-sessions-mcp]]
- **Azure App Service.** Exposes an OpenAPI 3.0.x REST API as one tools-only Streamable HTTP MCP server per app and publishes `/.well-known/oauth-protected-resource`. Enforce route authorization in your app alongside built-in MCP authorization.
  - [[cap:app-service-built-in-mcp]]
  - [[cap:app-service-mcp-auth-prm]]

### Centralized gateway with multiple servers

Route multiple domain MCP servers, such as sales, finance, and HR, through one gateway tier. Centralize Entra ID JWT validation, rate limiting, and Log Analytics diagnostics so client configurations point to a governed perimeter instead of individual backend URLs. See [Architecture patterns](enterprise/architecture-patterns.md) for the full multi-server topology.

### Multi-tenant deployment

Isolate tenant data using one of two topologies:

- **Separate subscriptions.** Deploy dedicated infrastructure per tenant when compliance requires strict isolation and separate billing.
- **Shared infrastructure.** Run shared stateless replicas with tenant-aware routing, JWT `tid` validation on every request, database row-level security, tenant-scoped managed identities, and cross-tenant monitoring.

## Operational considerations

Plan for five operational tradeoffs before moving remote MCP servers to production:

| Consideration | Impact | Mitigation |
|---|---|---|
| Infrastructure operations | Gateways, certificates, and scaling add maintenance | Start with managed services such as [[svc:ai-gateway]], [[svc:container-apps]], or [[svc:functions]] |
| Multi-tenant isolation | Risk of confused deputy or cross-user leakage | Use the On-Behalf-Of OAuth flow with [[svc:entra-id]], row-level security, and principal-bound state handles ([[risk:MCP10]]) |
| Versioning and rollouts | Breaking tool changes affect every connected agent | Use staged deployments, semantic tool versions, and `server/discover` |
| Discovery | Agents cannot find approved endpoints safely | Register approved servers in [[cap:api-center-mcp-registry]] ([[risk:MCP09]]) |
| Network latency | Remote hops add latency compared to local `stdio` | Design coarse-grained tools, deploy regionally, and avoid unsafe gateway caching |

## Summary

Use this checklist before promoting an MCP deployment to production:

- [ ] Deploy remote MCP servers over stateless Streamable HTTP rather than `stdio` or deprecated HTTP plus Server-Sent Events.
- [ ] Front servers with [[svc:ai-gateway]] or [[svc:apim]] and account for each gateway's documented MCP limits.
- [ ] Verify 2026-07-28 readiness for your chosen host and gateway, including `server/discover`, `405` on `GET` and `DELETE`, and retry idempotency.
- [ ] Disable static pool keys on Container Apps dynamic sessions and replace `mcp_extension` keys on Functions with Entra ID OAuth where supported.
- [ ] Address the Container Apps EasyAuth PRM gap before exposing Container Apps directly to OAuth MCP clients.
- [ ] Register approved servers in [[svc:api-center]] and start with read-only tools before enabling write operations.
- [ ] Keep Windows testing settings disabled on production workstations if any local MSIX-packaged `stdio` server is approved.

## Related security topics

Review these OWASP MCP Top 10 risks alongside your deployment design:

- [[risk:MCP01]] for credential storage, managed identities, and secret hygiene.
- [[risk:MCP02]] for gateway tool allowlists and least-privilege scopes.
- [[risk:MCP04]] for registry governance and supply-chain verification.
- [[risk:MCP07]] for Entra ID authentication, PRM, and token validation.
- [[risk:MCP08]] for Application Insights and Log Analytics audit trails.
- [[risk:MCP09]] for preventing shadow MCP servers with API Center and Azure Policy.
- [[risk:MCP10]] for multi-tenant isolation and opaque state handles.

## Next steps

Continue through the adoption journey or open related implementation guides:

- Review tool design and input validation in [Development best practices](development-best-practices.md).
- Plan organizational governance and identity controls in [Enterprise patterns](enterprise-patterns.md).
- Plan protocol upgrades and deprecation timelines in [Migration guidance](migration-guidance.md).
- Set policies for MCP extensions in [Extensions governance](extensions-governance.md).
- Audit your architecture against the [OWASP MCP Top 10](../mcp/index.md).

