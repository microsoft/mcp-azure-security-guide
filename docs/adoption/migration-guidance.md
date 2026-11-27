---
summary: "Wrap REST APIs with MCP patterns and plan for MCP specification 2026-07-28 deprecations."
eyebrow: "Adoption · Migrate"
icon: "swap-horizontal"
journey: migrate
---

# Migration guidance for existing APIs

<!-- guide:journey -->

**Who this is for.** Architects and API owners. Pick a pattern and check Azure gateway limits. Upgrade older MCP servers and plan for Model Context Protocol (MCP) specification 2026-07-28 deprecations.

## Overview

Most organizations already run REST APIs, microservices, and integration endpoints. Keep them. Put an MCP server in front to translate tool calls into backend calls. Current clients still call backends directly.

!!! tip "Smallest safe migration path"

    Start with one or two read-only operations that are already well documented and low risk. Expose them behind Azure API Management or Azure AI Gateway and observe calls. Add writes only after you verify authorization and telemetry.

## Migration scenarios

Match your API to a pattern:

| Current state | Recommended pattern | Effort | Key consideration |
|---|---|---|---|
| OpenAPI specification | Pattern 1: OpenAPI wrapper | Low | Add descriptions where schemas are sparse. |
| Selective endpoints only | Pattern 2: selective exposure | Medium | Split read-only, approval-gated write, and excluded endpoints. |
| New API built for agents | Pattern 3: MCP-first design | Medium | Design tools, schemas, and responses for models. |
| Legacy API with inconsistent schemas | Pattern 4: legacy API modernization | High | Standardize the API or build a facade. |

## Pattern 1: OpenAPI wrapper

Wrap documented REST APIs with OpenAPI.

### How it works {#architecture}

Parse the OpenAPI specification to extract endpoints, parameters, and response schemas, then expose selected operations as MCP tools. Two managed Azure options generate MCP tools:

- [[cap:apim-rest-to-mcp]]
- [[cap:app-service-built-in-mcp]]

Check three tradeoffs:

- **Single source of truth.** OpenAPI stays authoritative during incremental rollouts.
- **Translation limits.** Streaming, file uploads, and complex cross-parameter rules rarely map cleanly.
- **Route authorization.** Azure App Service built-in MCP skips route authorization. Enforce authentication and authorization in your gateway or app.

## Pattern 2: selective exposure

Use this when only a curated subset of a large API is safe for agents.

### How it works {#architecture_1}

Build an MCP server for approved operations only, proxy it, and register it in Azure API Center. Enforce controls with:

- [[cap:apim-mcp-passthrough]]
- [[cap:ai-gateway-mcp]]
- [[cap:ai-gateway-tool-controls]]
- [[cap:api-center-mcp-registry]]
- [[cap:apim-validate-entra-token]]

Apply three layers of control:

- **Per-tool controls.** Filter tools with AI Gateway allowlists and blocklists, where block rules win.
- **Layered authorization.** Define Microsoft Entra ID scopes or app roles such as `Orders.Read` and `Orders.Write`. Validate the audience (`aud`) claim and scopes at the gateway and server.
- **Approval gates.** Require human approval before destructive or high-impact writes.

## Pattern 3: MCP-first design

Use this for a new agent service or redesigned domain API.

### How it works {#architecture_2}

Put the MCP server over business logic and data behind API Management or AI Gateway. Add REST if non-agent clients need it.

Apply three rules:

- **Action-oriented tools.** Give each tool one job, a verb-noun name, a description, and a strict JSON Schema.
- **Gateway enforcement.** Put every production MCP server behind a gateway for token validation, rate limits, and Azure Monitor Application Insights telemetry.
- **Backend access.** Call downstream APIs with separate tokens or managed identities for Azure resources. Never forward caller tokens:
    - [[cap:managed-identities-uami]]
    - [[cap:entra-obo]]

### Considerations {#considerations}

MCP-first cuts translation overhead, requires team tool conventions, and may still need REST for non-agent clients.

## Pattern 4: legacy API modernization

Use this for legacy backends with inconsistent schemas, sparse documentation, or tightly coupled operations.

### Recommendation {#recommendation}

!!! note "Do not wrap a poorly structured legacy API directly"

    MCP does not fix weak APIs. Models cannot infer undocumented dependencies better than developers can, and inconsistent endpoints are harder to govern and easier to exploit.

Choose one path:

- **Modernize the API first.** Standardize OpenAPI or JSON Schema, document errors, and simplify multi-step calls before Pattern 1 or 2.
- **Build a facade.** Build a Pattern 3 facade to hide legacy quirks and translate tool calls.

## Protocol version and deprecation plan

Plan to upgrade servers on MCP specification 2025-11-25 or earlier to [MCP specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28) during API migration.

!!! spec "Changed in 2026-07-28"

    Specification 2026-07-28 removes protocol-level sessions, `Mcp-Session-Id`, and the `initialize` handshake under Specification Enhancement Proposals (SEPs) SEP-2567 and SEP-2575. Migrate servers that require `initialize`. See [What's new](../whats-new.md).

Follow seven steps:

1. **Implement `server/discover`.** Every 2026-07-28 server must return `supportedVersions`, `capabilities`, `instructions`, `ttlMs`, and `cacheScope` on [`server/discover`](https://modelcontextprotocol.io/specification/2026-07-28/server/discover).
2. **Test `UnsupportedProtocolVersionError`.** Pin supported versions. Verify unsupported ones return HTTP `400` and JSON-RPC `-32022` with `data.supported` and `data.requested` per [MCP versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning).
3. **Adopt Multi Round-Trip Requests (MRTR).** Specification 2026-07-28 drops server-initiated requests. Use MRTR for elicitation, and for Sampling and Roots until you replace them in step 7.
4. **Validate mirrored headers.** Require `Mcp-Method` on all requests, plus `Mcp-Name` on `tools/call`, `resources/read`, `prompts/get`, and Tasks `tasks/*`. Reject mismatches with HTTP `400` and JSON-RPC `-32020`.
5. **Handle legacy requests.** Return HTTP `405 Method Not Allowed` on `GET` and `DELETE` to the MCP endpoint. Ignore `Mcp-Session-Id` and `Last-Event-ID` and never mint session IDs.
6. **Leave HTTP plus Server-Sent Events now.** The specification deprecated it on 2025-03-26, and removal eligibility began three months after SEP-2596 reached Final on 2026-05-18. Move to Streamable HTTP now.
7. **Plan removals from 2027-07-28.** SEP-2577 deprecates Roots, Sampling, and Logging, and 2026-07-28 deprecates Dynamic Client Registration (DCR). Support lasts at least 12 months, and revisions on or after 2027-07-28 may remove them per the [deprecated features registry](https://modelcontextprotocol.io/specification/2026-07-28/deprecated). Active security risks can cut this window to 90 days. Replace each:
    - **Roots.** Pass directories or files in tool parameters, resource URIs, or server configuration.
    - **Sampling.** Call LLM provider APIs directly.
    - **Logging.** Log to `stderr` for `stdio` and use OpenTelemetry.
    - **Dynamic Client Registration (DCR).** Use pre-registered credentials or Client ID Metadata Documents (CIMD). Entra ID offers [[cap:entra-cimd]].

## Azure-specific considerations

Check API Management MCP limits on [Deployment architecture](deployment-architecture.md#remote-mcp-architecture) first.

Verify 2026-07-28 gateway support before cutover:

- [[cap:apim-mcp-2026-07-28]]
- [[cap:ai-gateway-mcp-2026-07-28]]

Cover four areas:

- **Identity.** Validate Entra ID tokens at the gateway and server. Use Entra ID On-Behalf-Of or managed identities downstream, never client tokens.
- **Rate limits.** Set per-caller gateway limits against high-volume agent loops. Watch anomalies in Application Insights.
- **Data transformation.** In the MCP server, flatten verbose or nested payloads to return only needed fields.
- **Versioning and rollout.** Version backend routes like `/v1/` and `/v2/`. Give a deprecation window before breaking changes to tool schemas.

## Migration checklist

Verify before rollout:

- [ ] Audit schemas, documentation, and error responses first.
- [ ] Start read-only and gate writes behind approval.
- [ ] Pick a pattern and register in [[svc:api-center]].
- [ ] Validate [[svc:entra-id]] tokens with separate downstream authentication, never passthrough.
- [ ] Pin protocol versions and implement `server/discover`.
- [ ] Test HTTP `400` and JSON-RPC `-32022` `UnsupportedProtocolVersionError`.
- [ ] Move HTTP plus Server-Sent Events to Streamable HTTP now.
- [ ] Replace Roots, Sampling, Logging, and DCR before 2027-07-28.
- [ ] Set rate limits, [[svc:app-insights]] telemetry, and agent tests before wider scope.

## Next steps

Review these OWASP MCP Top 10, 2025 edition risks:

- [[risk:MCP01]]
- [[risk:MCP02]]
- [[risk:MCP07]]
- [[risk:MCP08]]
- [[risk:MCP09]]
- [[risk:MCP10]]

Continue the journey:

- Review the decision criteria in [When to use MCP](when-to-use-mcp.md).
- [Development best practices](development-best-practices.md) for tool and schema design.
- [Deployment architecture](deployment-architecture.md) for Azure hosting and gateways.
- [Extensions governance](extensions-governance.md) for extension stages and deprecations.

