---
summary: "Security changes across Model Context Protocol (MCP) releases from 2025-03-26 through 2026-07-28, post-release drafts, and guide revisions."
icon: history
---

# What's new

[Model Context Protocol (MCP) specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28) is the latest stable revision, published on 2026-07-28 after a 2026-05-29 release candidate. No newer revision or release candidate exists as of 2026-11-26. Specification Enhancement Proposal (SEP) [SEP-3398](https://modelcontextprotocol.io/seps/3398-release-cycle-updates) sets a March and September cadence. The next revisions target 2027-03-30 and 2027-09-28.

## MCP specification 2026-07-28

Read the [2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) and the [2026-07-28 deprecated features registry](https://modelcontextprotocol.io/specification/2026-07-28/deprecated).

!!! spec "Breaking changes in 2026-07-28"
    Update MCP servers and clients for stateless Streamable HTTP, `server/discover`, and per-request `_meta` fields (SEP-2567, SEP-2575).

### Stateless protocol and state handles

This revision removes protocol-level sessions, `Mcp-Session-Id`, `initialize`, `ping`, `logging/setLevel`, `notifications/roots/list_changed`, and Server-Sent Events (SSE) resumability (SEP-2567, SEP-2575). Every request carries `_meta["io.modelcontextprotocol/protocolVersion"]` and `_meta["io.modelcontextprotocol/clientCapabilities"]`. MCP servers must implement `server/discover`, return HTTP 400 with `-32022` on a protocol version mismatch, and never accept opaque state handles as authentication. They should return HTTP 405 on `GET` and `DELETE` requests and ignore inbound `Mcp-Session-Id` and `Last-Event-ID` headers. `subscriptions/listen` replaces the `GET` stream.

See [[risk:MCP01]], [[risk:MCP10]], [Migration guidance](adoption/migration-guidance.md), [Deployment architecture](adoption/deployment-architecture.md).

### Request metadata headers

All requests require `Mcp-Method` and `MCP-Protocol-Version` equal to `_meta["io.modelcontextprotocol/protocolVersion"]`, plus `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get` (SEP-2243). With the Tasks extension, `Mcp-Name` carries the task ID on `tasks/get`, `tasks/update`, and `tasks/cancel`. Primitive `inputSchema` properties may map to `Mcp-Param-*` headers through `x-mcp-header`, and those headers should not carry secrets or personal data. MCP servers must reject header and body mismatches with HTTP 400 and `-32020` (`HeaderMismatch`).

See [[risk:MCP02]], [Deployment architecture](adoption/deployment-architecture.md), [Security review skill](tools/security-review-skill.md).

### Multi Round-Trip Requests (MRTR)

MRTR replaces server-initiated sampling, elicitation, and roots calls with `InputRequiredResult` and `inputResponses` retries on `tools/call`, `prompts/get`, and `resources/read` (SEP-2322). It replaces `elicitationId` and `notifications/elicitation/complete` with an opaque `requestState` string and retires `-32042`. MCP servers must protect `requestState` integrity whenever it affects authorization, resource access, or business logic.

See [[risk:MCP01]], [[risk:MCP06]], [[risk:MCP08]].

### Authorization and DCR deprecation

This revision deprecates Dynamic Client Registration (DCR) (PR #2858). Authorization servers should return the RFC 9207 `iss` parameter (SEP-2468) and must advertise `authorization_response_iss_parameter_supported` when they do. MCP clients must apply RFC 9207 Section 2.4 before they send an authorization code. That check rejects an absent `iss` only when the authorization server advertises support. MCP clients must bind pre-registered and DCR credentials to their issuer (SEP-2352) and send `application_type` during legacy DCR (SEP-837). MCP servers should not advertise `offline_access` in `WWW-Authenticate` or `scopes_supported` (SEP-2207).

See [[risk:MCP07]], [Migration guidance](adoption/migration-guidance.md), [Security review skill](tools/security-review-skill.md).

### Cache control metadata

Complete results from `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, and `resources/read` must include `ttlMs` and `cacheScope`, set to `public` or `private` (SEP-2549, PR #2855). Results from `tools/call` omit both fields. Caches must not store retries with `inputResponses` or `requestState`, and `cacheScope` does not enforce access control.

See [[risk:MCP10]], [Migration guidance](adoption/migration-guidance.md), [Security review skill](tools/security-review-skill.md).

### Schema safety and tool order

This revision allows any JSON Schema 2020-12 keyword, prohibits automatic dereferencing of network `$ref` URIs, and recommends bounds on schema composition (SEP-2106). MCP servers should return deterministic `tools/list` order for client and prompt caching (PR #2516).

See [[risk:MCP03]], [Development best practices](adoption/development-best-practices.md), [Security review skill](tools/security-review-skill.md).

### Errors and trace context

This revision requires `resultType` on results, moves resource-not-found from `-32002` to `-32602`, and reserves `-32020` through `-32099` for MCP errors. It reserves the `_meta` keys `traceparent`, `tracestate`, and `baggage` for W3C Trace Context and Baggage formats when present. References: SEP-2322, SEP-2164, SEP-414.

See [[risk:MCP08]], [Development best practices](adoption/development-best-practices.md).

### Extensions and Tasks

This revision adds `_meta["io.modelcontextprotocol/clientCapabilities"].extensions` and moves Tasks into the `io.modelcontextprotocol/tasks` MCP extension (SEP-2133, SEP-2663). The Tasks extension removes `tasks/list` and requires unguessable task IDs plus per-request authentication and authorization on every task request.

See [Extensions governance](adoption/extensions-governance.md), [Development best practices](adoption/development-best-practices.md), [Security review skill](tools/security-review-skill.md).

### Feature lifecycle and deprecations

This revision sets the deprecation policy and deprecates roots, sampling, logging, and DCR (SEP-2596, SEP-2577). Those features become eligible for removal in the first revision on or after 2027-07-28, or after 90 days for an active security risk. SEP-2596 reclassified HTTP plus Server-Sent Events as deprecated on 2026-05-18 with a 3-month removal window, so that transport is eligible now.

See [Migration guidance](adoption/migration-guidance.md), [Deployment architecture](adoption/deployment-architecture.md), [Extensions governance](adoption/extensions-governance.md).

### Security best practices

[Security Best Practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices) replaces Session Hijacking with State Handle Hijacking. It adds guidance on server-side request forgery (SSRF), stdio proxies, mix-up attacks, localhost redirect impersonation, Client ID Metadata Documents (CIMD) trust, and OAuth URL validation. That URL validation rejects `javascript:`, `data:`, and `file:` schemes and instructs MCP clients never to open URLs through a shell. [Local Server Security](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/local-server-security) shipped on 2026-07-29 (both published without a SEP).

See [[risk:MCP05]], [[risk:MCP07]], [[risk:MCP10]], [Deployment architecture](adoption/deployment-architecture.md).

## Post-release updates and draft

!!! spec "Not part of MCP specification 2026-07-28"
    Updates merged after 2026-07-28 sit outside any dated core release (checked on 2026-11-26). Track them in the [draft changelog](https://modelcontextprotocol.io/specification/draft/changelog) and the [extensions overview](https://modelcontextprotocol.io/extensions/overview) ahead of the 2027-03-30 target.

| Date | Change | Reference | Guide pages |
|---|---|---|---|
| 2026-10-23 | Published the 2026-07-28 revision of the Stable `io.modelcontextprotocol/enterprise-managed-authorization` extension with Identity Assertion JWT Authorization Grants (ID-JAG). | [Enterprise-Managed Authorization](https://modelcontextprotocol.io/extensions/auth/enterprise-managed-authorization) | [Enterprise patterns](adoption/enterprise-patterns.md), [Extensions governance](adoption/extensions-governance.md) |
| 2026-10-29 | Defined the Experimental, Beta, and Stable MCP extension stages, with extensions disabled by default at every stage. | [SEP-3392](https://modelcontextprotocol.io/seps/3392-extension-lifecycle) | [Extensions governance](adoption/extensions-governance.md) |
| 2026-11-06 | Restored the optional `_meta` field on `CreateMessageRequestParams`, `ElicitRequestFormParams`, `ElicitRequestURLParams`, `ElicitResult`, and `ListRootsResult` in the draft specification. | PR #3469 | Draft only |
| 2026-11-09 | Updated the draft CIMD reference from `-00` to `-03` as mandatory for CIMD implementations. Released 2026-07-28 text still cites `-00`. | [Draft changelog](https://modelcontextprotocol.io/specification/draft/changelog) | [[risk:MCP07]] |
| 2026-11-19 | Added the Beta Events extension. | SEP-3415 | [Extensions governance](adoption/extensions-governance.md) |

As of 2026-11-26, Stable extensions are OAuth Client Credentials, Enterprise-Managed Authorization, and MCP Apps. Beta extensions are Tasks (`Beta, to Core`), Skills, Server Cards, and Events.

## MCP specification 2025-11-25

See the [2025-11-25 changelog](https://modelcontextprotocol.io/specification/2025-11-25/changelog) for the full release, published on 2025-11-25:

- Specification 2025-11-25 recommended CIMD (SEP-991, PR #1296). It added incremental scope consent through `WWW-Authenticate` challenges (SEP-835) and OpenID Connect Discovery (PR #797). It also aligned RFC 9728 Protected Resource Metadata (PRM) discovery (SEP-985) and required explicit PKCE `S256` and `code_challenge_methods_supported` checks. See [[risk:MCP07]].
- Streamable HTTP MCP servers must return HTTP 403 Forbidden for invalid `Origin` headers (PR #1439). The release also added SSE polling and resumption (SEP-1699, removed in 2026-07-28). See [[risk:MCP07]] and [Deployment architecture](adoption/deployment-architecture.md).
- Specification 2025-11-25 added URL-mode elicitation (SEP-1036), tool calls in sampling (SEP-1577), and experimental core tasks (SEP-1686, moved to an MCP extension in 2026-07-28). It soft-deprecated two `includeContext` values. See [[risk:MCP01]], [[risk:MCP06]], and [Development best practices](adoption/development-best-practices.md).
- Specification 2025-11-25 made JSON Schema 2020-12 the default dialect (SEP-1613) and turned input validation errors into tool execution errors (SEP-1303). See [Development best practices](adoption/development-best-practices.md).
- Specification 2025-11-25 added local server compromise and scope minimization guidance to the Security Best Practices page (SEP-1024). The release announcement introduced OAuth Client Credentials (SEP-1046) and Enterprise-Managed Authorization (SEP-990). See [[risk:MCP02]] and [Enterprise patterns](adoption/enterprise-patterns.md).

## MCP specification 2025-06-18

See the [2025-06-18 changelog](https://modelcontextprotocol.io/specification/2025-06-18/changelog) for the full release, published on 2025-06-18:

- Specification 2025-06-18 made MCP servers OAuth 2.1 resource servers with RFC 9728 Protected Resource Metadata (PR #338). MCP clients must implement RFC 8707 resource indicators (PR #734). See [[risk:MCP07]] and [[risk:MCP01]].
- The new Security Best Practices page banned token passthrough and covered confused deputy and session hijacking. MCP clients must use PKCE. Authorization servers must rotate refresh tokens for public clients. See [[risk:MCP01]] and [[risk:MCP07]].
- Specification 2025-06-18 required the `MCP-Protocol-Version` HTTP header (PR #548) and removed JSON-RPC batching (PR #416). See [Deployment architecture](adoption/deployment-architecture.md).
- Specification 2025-06-18 introduced elicitation (PR #382). MCP servers must not request sensitive information through it. Since 2025-11-25, that ban applies to form mode, and secrets use URL mode. See [[risk:MCP01]] and [[risk:MCP06]].

## MCP specification 2025-03-26

See the [2025-03-26 changelog](https://modelcontextprotocol.io/specification/2025-03-26/changelog) for the full release, published on 2025-03-26:

- Specification 2025-03-26 added an OAuth 2.1 authorization framework for HTTP-based MCP servers (PR #133). See [[risk:MCP07]].
- Specification 2025-03-26 replaced HTTP plus Server-Sent Events with Streamable HTTP and `Mcp-Session-Id` (PR #206). MCP servers still validate the `Origin` header against DNS rebinding under the 2024-11-05 rule. See [[risk:MCP07]], [Deployment architecture](adoption/deployment-architecture.md), and [Migration guidance](adoption/migration-guidance.md).
- Specification 2025-03-26 added tool annotations (PR #185), which MCP clients must treat as untrusted unless they come from trusted servers. It also added JSON-RPC batching (PR #228), which 2025-06-18 removed. See [[risk:MCP03]].

## Guide changes

### 2026-11-26

This revision aligns the guide with MCP specification 2026-07-28, the OWASP MCP Top 10, 2025 edition, and Azure services:

- All 10 risk pages, all adoption pages, and the security review skill cover the 2026-07-28 changes above.
- All 10 risk pages add upstream OWASP mitigations and checked Kusto queries. They also add checked Bicep, API Management policy, Python, and Azure Policy samples where they apply.
- [[risk:MCP03]] adds the 5 static tool-poisoning indicators and client-side tool risk gating. [[risk:MCP06]] notes its title history (`Intent Flow Subversion` and `Prompt Injection via Contextual Payloads`).
- The new maintainer [OWASP framework crosswalk](mcp/crosswalk.md) maps MCP01 through MCP10 to OWASP Top 10 for LLM Applications 2025 and 2026. It also maps them to OWASP Top 10 for Agentic Applications 2026.
- Coverage for MCP05 and MCP06 moved from Full to Partial, and MCP03 and MCP09 moved from New guidance to Partial.
- [Development best practices](adoption/development-best-practices.md) and [Enterprise patterns](adoption/enterprise-patterns.md) split into subpages. [Adoption overview](adoption/index.md) joined the navigation, and the reference architecture diagram moved to the [OWASP MCP Top 10 hub](mcp/index.md).
- Dated status badges from shared data files replaced static labels. New guidance covers Azure AI Gateway, Microsoft Entra Agent ID, Microsoft Foundry Toolboxes and Browser Automation, and Azure MCP Server 3.0.0 tool scoping. It also covers built-in Azure Policy definitions for Foundry MCP endpoints and Windows on-device MCP containment. Platform limits cover Azure API Management, Azure Functions, Azure Container Apps, and Azure App Service.
- The site adds [Start here](start/index.md), [Minimum safe baseline](start/baseline.md), [Glossary](glossary.md), [Azure services](mcp/azure-services.md), [MCP security incidents](mcp/incidents.md), [Extensions governance](adoption/extensions-governance.md), [Security review skill](tools/security-review-skill.md), and What's new.
- Inline SVG attack and solution diagrams replace static images. [Workshop](workshop/index.md) adds camp-to-risk maps and the protocol version note for the Sherpa labs.

