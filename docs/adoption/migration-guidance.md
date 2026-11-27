---
summary: "Expose existing REST APIs through MCP with safe migration patterns and plan for MCP specification 2026-07-28 deprecations."
eyebrow: "Adoption · Migrate"
icon: "swap-horizontal"
journey: migrate
---

# Migration guidance for existing APIs

<!-- guide:journey -->

**Who this is for.** Architects and API owners use this page to wrap existing services for AI agents or upgrade older MCP servers to Model Context Protocol (MCP) specification 2026-07-28. You choose a migration pattern, account for Azure gateway limits, and schedule protocol deprecation work.

## Overview

Most organizations already run REST APIs, microservices, and integration endpoints. You do not need to replace those APIs with MCP. Place an MCP server in front of them to translate agent tool calls into backend API requests. Existing clients continue to call the backend directly.

!!! tip "Smallest safe migration path"

    Start with one or two read-only operations that are already well documented and low risk. Expose them through a remote MCP server behind Azure API Management or Azure AI Gateway, and observe how agents call them. Add write operations only after you verify authorization and telemetry.

## Migration scenarios

Map your current API state to a migration pattern before writing code.

| Current state | Recommended pattern | Effort | Key consideration |
|---|---|---|---|
| Existing OpenAPI specification | Pattern 1: OpenAPI wrapper | Low | Add clear natural-language descriptions where the schema is sparse. |
| Selective endpoints only | Pattern 2: selective exposure | Medium | Separate read-only operations, approval-gated writes, and excluded endpoints. |
| New API built for agents | Pattern 3: MCP-first design | Medium | Optimize tool names, schemas, and responses for model invocation from day one. |
| Legacy API with inconsistent schemas | Pattern 4: legacy API modernization | High | Standardize the API or place a facade in front of it before exposing tools. |

## Pattern 1: OpenAPI wrapper

Use this pattern to expose selected endpoints from a documented REST API that already has an OpenAPI specification.

### How it works {#architecture}

Parse the OpenAPI specification to extract endpoints, parameters, and response schemas, then expose selected operations as MCP tools. On Azure, two managed options generate MCP tools directly from a REST API:

- [[cap:apim-rest-to-mcp]]
- [[cap:app-service-built-in-mcp]]

Account for three tradeoffs:

- **Single source of truth.** The OpenAPI specification stays authoritative while you roll out endpoints incrementally.
- **Mapping limits.** Streaming endpoints, file uploads, and complex cross-parameter dependencies rarely map cleanly to model tools.
- **Route authorization.** Azure App Service built-in MCP does not enforce route authorization, so enforce authentication and authorization in your gateway or application layer.

## Pattern 2: selective exposure

Use this pattern when a backend API has dozens of endpoints and only a curated subset is safe for AI agents.

### How it works {#architecture_1}

Build a dedicated MCP server that exposes only approved operations. Proxy it through a gateway and register it in Azure API Center. Use these Azure capabilities to enforce selective exposure:

- [[cap:apim-mcp-passthrough]]
- [[cap:ai-gateway-mcp]]
- [[cap:ai-gateway-tool-controls]]
- [[cap:api-center-mcp-registry]]
- [[cap:apim-validate-entra-token]]

Apply three layers of control:

- **Per-tool gateway controls.** Use AI Gateway allowlists and blocklists, where block rules win, to filter exposed tools before requests reach the backend.
- **Layered authorization.** Define granular Microsoft Entra ID scopes or app roles such as `Orders.Read` and `Orders.Write`. Validate the audience (`aud`) claim and required scopes at the gateway and again in your MCP server code.
- **Approval gates.** Require human confirmation before executing destructive or high-impact write tools.

## Pattern 3: MCP-first design

Use this pattern when you build a new service for AI agents or re-architect an existing domain API.

### How it works {#architecture_2}

Design the MCP server as the primary interface over your business logic and data layers, and deploy it behind API Management or AI Gateway. You can add traditional REST endpoints alongside the MCP server later if non-agent clients need them.

Apply these design rules:

- **Action-oriented tools.** Give each tool one responsibility, a clear verb-noun name, a natural-language description, and a strict JSON Schema.
- **Gateway enforcement.** Place every production MCP server behind a gateway for token validation, rate limiting, and centralized Azure Monitor Application Insights telemetry.
- **Backend access.** Authenticate downstream data calls with separate tokens or managed identities for Azure resources. Never pass the caller's access token straight through to downstream APIs:
    - [[cap:managed-identities-uami]]
    - [[cap:entra-obo]]

### Considerations {#considerations}

An MCP-first design removes translation overhead. It requires team agreement on tool design conventions, and non-agent integrations may still need REST endpoints.

## Pattern 4: legacy API modernization

Use this pattern when a legacy backend has inconsistent schemas, sparse documentation, or tightly coupled operations.

### Recommendation {#recommendation}

!!! note "Do not wrap a poorly structured legacy API directly"

    MCP does not fix weak API design. A language model cannot infer undocumented dependencies better than a human developer, and inconsistent endpoints are harder to govern and easier to exploit.

Follow one of two paths instead:

- **Modernize the API first.** Standardize schemas with OpenAPI or JSON Schema, document error responses, and simplify multi-step operations. Then apply Pattern 1 or Pattern 2.
- **Build a facade.** Create an MCP-first facade using Pattern 3 that hides legacy quirks and translates clean tool calls into legacy backend requests.

## Protocol version and deprecation plan

If you already run MCP servers on MCP specification 2025-11-25 or earlier, plan your upgrade to [MCP specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28) alongside your API migration.

!!! spec "Changed in 2026-07-28"

    Specification 2026-07-28 removes protocol-level sessions, `Mcp-Session-Id`, and the `initialize` handshake under Specification Enhancement Proposals (SEPs) SEP-2567 and SEP-2575. Servers that still require `initialize` implement an older revision and need migration. See [What's new](../whats-new.md) for the full release breakdown.

Complete these protocol migration steps:

1. **Implement `server/discover`.** Every 2026-07-28 server must implement [`server/discover`](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) to return `supportedVersions`, `capabilities`, `instructions`, `ttlMs`, and `cacheScope`.
2. **Test `UnsupportedProtocolVersionError` handling.** Pin the protocol versions your server supports. Verify that an unsupported version returns HTTP `400` and JSON-RPC error `-32022` with `data.supported` and `data.requested`, per [MCP versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning).
3. **Adopt Multi Round-Trip Requests (MRTR).** Specification 2026-07-28 no longer supports server-initiated requests. Return elicitation requests through MRTR. Sampling and Roots also travel through MRTR until they are removed, so plan their replacement in step 7.
4. **Validate mirrored request headers.** Require `Mcp-Method` on every request. Require `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get`, plus `tasks/*` when you use the Tasks extension. Reject header and body mismatches with HTTP `400` and JSON-RPC error `-32020`.
5. **Handle legacy transport requests safely.** Return HTTP `405 Method Not Allowed` on `GET` and `DELETE` requests to the MCP endpoint. Ignore `Mcp-Session-Id` and `Last-Event-ID` headers from older clients and never mint session IDs.
6. **Migrate off HTTP plus Server-Sent Events immediately.** HTTP plus Server-Sent Events has been deprecated since 2025-03-26 and became eligible for removal three months after SEP-2596 reached Final on 2026-05-18. Move remaining endpoints to Streamable HTTP now.
7. **Schedule 2027-07-28 deprecation migrations.** SEP-2577 deprecates Roots, Sampling, and Logging, and 2026-07-28 deprecates Dynamic Client Registration (DCR). Each stays supported for at least 12 months. The first specification revision released on or after 2027-07-28 may remove them, per the [deprecated features registry](https://modelcontextprotocol.io/specification/2026-07-28/deprecated). That window can shrink to 90 days for an active security risk. Plan these replacements:

    - **Roots.** Pass directories or files through tool parameters, resource URIs, or server configuration.
    - **Sampling.** Call LLM provider APIs directly.
    - **Logging.** Log to `stderr` for `stdio` servers and use OpenTelemetry.
    - **Dynamic Client Registration (DCR).** Migrate DCR clients to pre-registered credentials or Client ID Metadata Documents (CIMD) before the window closes. On Entra ID, CIMD is [[cap:entra-cimd]].

## Azure-specific considerations

Review the API Management MCP limits on [Deployment architecture](deployment-architecture.md#remote-mcp-architecture) before promoting a migrated MCP server to production.

Verify stateless 2026-07-28 gateway support before switching traffic:

- [[cap:apim-mcp-2026-07-28]]
- [[cap:ai-gateway-mcp-2026-07-28]]

Address four integration areas during rollout:

- **Authentication and identity.** Authenticate MCP clients with Entra ID and validate tokens at the gateway and in server code. Obtain separate downstream tokens through Entra ID On-Behalf-Of or managed identities, and never forward a client token to downstream APIs.
- **Rate limiting and quotas.** Apply per-caller rate limits at the gateway to protect backend APIs from high-volume agent loops, and monitor anomalies in Application Insights.
- **Data transformation.** Flatten verbose or nested backend payloads in the MCP server so tool outputs return only the fields the agent needs.
- **Versioning and rollout.** Version backend routes such as `/v1/` and `/v2/`, and avoid breaking existing tool schemas without a planned deprecation window.

## Migration checklist

Verify each item before exposing migrated APIs to production agents:

- [ ] Assess API schema quality, documentation, and error handling before wrapping endpoints.
- [ ] Select a read-only subset of operations first and define approval gates for write tools.
- [ ] Choose your migration pattern and register the server in [[svc:api-center]].
- [ ] Enforce [[svc:entra-id]] token validation and separate downstream authentication with no token passthrough.
- [ ] Pin supported protocol versions and implement `server/discover`.
- [ ] Test HTTP `400` and JSON-RPC `-32022` `UnsupportedProtocolVersionError` responses for unsupported versions.
- [ ] Migrate any HTTP plus Server-Sent Events server to Streamable HTTP immediately.
- [ ] Schedule migrations off Roots, Sampling, Logging, and Dynamic Client Registration before 2027-07-28.
- [ ] Apply gateway rate limits, configure [[svc:app-insights]] telemetry, and test with sample agents before expanding tool scope.

## Next steps

Review these OWASP MCP Top 10, 2025 edition risks during migration: [[risk:MCP01]], [[risk:MCP02]], [[risk:MCP07]], [[risk:MCP08]], [[risk:MCP09]], and [[risk:MCP10]].

Continue through the adoption journey:

- Review the decision criteria in [When to use MCP](when-to-use-mcp.md).
- Apply tool and schema guidance in [Development best practices](development-best-practices.md).
- Compare hosting and gateway options in [Deployment architecture](deployment-architecture.md).
- Track deprecated features and extension stages in [Extensions governance](extensions-governance.md).

