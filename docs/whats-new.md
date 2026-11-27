---
summary: "Security changes across Model Context Protocol (MCP) specification releases from 2025-03-26 through 2026-07-28, post-release draft updates, and dated guide revisions."
icon: history
---

# What's new

[Model Context Protocol (MCP) specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28) is the latest stable revision, published on 2026-07-28 after a 2026-05-29 release candidate. No newer revision or release candidate exists as of 2026-11-26. Specification Enhancement Proposal (SEP) [SEP-3398](https://modelcontextprotocol.io/seps/3398-release-cycle-updates) sets a March and September release cadence. The next revision is targeted for 2027-03-30, followed by 2027-09-28.

## MCP specification 2026-07-28

MCP specification 2026-07-28 was published on 2026-07-28. Read the [2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) and the [2026-07-28 deprecated features registry](https://modelcontextprotocol.io/specification/2026-07-28/deprecated).

!!! spec "Breaking changes in 2026-07-28"
    MCP specification 2026-07-28 removes protocol-level sessions, the `Mcp-Session-Id` header, and the `initialize` handshake under SEP-2567 and SEP-2575. Every request carries `_meta["io.modelcontextprotocol/protocolVersion"]` and `_meta["io.modelcontextprotocol/clientCapabilities"]`, and every MCP server must implement `server/discover`.

### Stateless protocol and state handles

MCP specification 2026-07-28 removes protocol-level sessions, `Mcp-Session-Id`, `initialize`, `ping`, `logging/setLevel`, `notifications/roots/list_changed`, and Server-Sent Events (SSE) resumability. It requires `server/discover`, HTTP 400 with `-32022` on a protocol version mismatch, and per-request `_meta["io.modelcontextprotocol/protocolVersion"]` and `_meta["io.modelcontextprotocol/clientCapabilities"]` fields. MCP servers should return HTTP 405 on `GET` and `DELETE` requests and ignore incoming `Mcp-Session-Id` and `Last-Event-ID` headers. The `subscriptions/listen` method replaces the `GET` stream, and opaque state handles must not act as authentication.

Reference: SEP-2567, SEP-2575.

Covered in: [[risk:MCP01]], [[risk:MCP10]], [Migration guidance](adoption/migration-guidance.md), [Deployment architecture](adoption/deployment-architecture.md).

### Request metadata headers

MCP specification 2026-07-28 requires `Mcp-Method` on all requests, `MCP-Protocol-Version` matching `_meta["io.modelcontextprotocol/protocolVersion"]`, and `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get`. With the Tasks extension, `Mcp-Name` carries the task ID on `tasks/get`, `tasks/update`, and `tasks/cancel`. Primitive `inputSchema` properties may map to `Mcp-Param-*` headers through `x-mcp-header`, and those headers should not carry secrets or personal data. MCP servers must reject header and body mismatches with HTTP 400 and `-32020` (`HeaderMismatch`).

Reference: SEP-2243.

Covered in: [[risk:MCP02]], [Deployment architecture](adoption/deployment-architecture.md), [Security review skill](tools/security-review-skill.md).

### Multi Round-Trip Requests (MRTR)

Multi Round-Trip Requests (MRTR) replaces server-initiated sampling, elicitation, and roots calls with `InputRequiredResult` and `inputResponses` retries on `tools/call`, `prompts/get`, and `resources/read`. It replaces `elicitationId` and `notifications/elicitation/complete` with an opaque `requestState` string, and it retires `-32042`. MCP servers must protect `requestState` integrity whenever it affects authorization, resource access, or business logic.

Reference: SEP-2322.

Covered in: [[risk:MCP01]], [[risk:MCP06]], [[risk:MCP08]].

### Authorization and DCR deprecation

MCP specification 2026-07-28 deprecates Dynamic Client Registration (DCR). Authorization servers should return the RFC 9207 `iss` parameter and must advertise `authorization_response_iss_parameter_supported` when they do. MCP clients must apply RFC 9207 Section 2.4 before sending an authorization code. That check rejects a missing `iss` only when the authorization server advertises support. MCP clients must also bind pre-registered and DCR credentials to the issuing authorization server and send `application_type` during legacy DCR. MCP servers should not advertise `offline_access` in `WWW-Authenticate` or `scopes_supported`.

Reference: PR #2858, SEP-2468, SEP-2352, SEP-837, SEP-2207.

Covered in: [[risk:MCP07]], [Migration guidance](adoption/migration-guidance.md), [Security review skill](tools/security-review-skill.md).

### Cache control metadata

Complete results from `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, and `resources/read` must include `ttlMs` and `cacheScope`, set to `public` or `private`. Results from `tools/call` do not carry these fields. Retries with `inputResponses` or `requestState` must not be cached, and `cacheScope` is not an access control mechanism.

Reference: SEP-2549, PR #2855.

Covered in: [[risk:MCP10]], [Migration guidance](adoption/migration-guidance.md), [Security review skill](tools/security-review-skill.md).

### Schema safety and tool order

MCP specification 2026-07-28 allows any JSON Schema 2020-12 keyword, prohibits automatic dereferencing of network `$ref` URIs, and recommends bounds on schema composition. It also recommends deterministic `tools/list` order to support client caching and prompt caching.

Reference: SEP-2106, PR #2516.

Covered in: [[risk:MCP03]], [Development best practices](adoption/development-best-practices.md), [Security review skill](tools/security-review-skill.md).

### Errors and trace context

MCP specification 2026-07-28 requires `resultType` on results, moves resource-not-found from `-32002` to `-32602`, and reserves `-32020` through `-32099` for MCP errors. It reserves the `_meta` keys `traceparent`, `tracestate`, and `baggage` for W3C Trace Context and Baggage formats when present.

Reference: SEP-2322, SEP-2164, SEP-414.

Covered in: [[risk:MCP08]], [Development best practices](adoption/development-best-practices.md).

### Extensions and Tasks

MCP specification 2026-07-28 adds the `extensions` capability field under `_meta["io.modelcontextprotocol/clientCapabilities"].extensions` and moves Tasks into the `io.modelcontextprotocol/tasks` MCP extension. The Tasks extension requires unguessable task IDs and per-request authentication and authorization on every task request, and removes `tasks/list`.

Reference: SEP-2133, SEP-2663.

Covered in: [Extensions governance](adoption/extensions-governance.md), [Development best practices](adoption/development-best-practices.md), [Security review skill](tools/security-review-skill.md).

### Feature lifecycle and deprecations

MCP specification 2026-07-28 establishes the deprecation policy and deprecates roots, sampling, logging, and DCR. Those features become eligible for removal in the first revision released on or after 2027-07-28, or after 90 days for an active security risk. SEP-2596 reclassified HTTP plus Server-Sent Events as deprecated with removal eligibility three months after it merged on 2026-05-18, so that transport is eligible for removal now.

Reference: SEP-2596, SEP-2577.

Covered in: [Migration guidance](adoption/migration-guidance.md), [Deployment architecture](adoption/deployment-architecture.md), [Extensions governance](adoption/extensions-governance.md).

### Security best practices

The [Security Best Practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices) page replaces Session Hijacking with State Handle Hijacking. It adds guidance on server-side request forgery (SSRF), stdio proxies, mix-up attacks, localhost redirect impersonation, Client ID Metadata Documents (CIMD) trust, and OAuth URL validation. That URL validation guidance rejects `javascript:`, `data:`, and `file:` schemes and instructs clients never to open URLs through a shell. The specification site added [Local Server Security](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/local-server-security) on 2026-07-29.

Reference: Security Best Practices and Local Server Security pages, published without a SEP.

Covered in: [[risk:MCP05]], [[risk:MCP07]], [[risk:MCP10]], [Deployment architecture](adoption/deployment-architecture.md).

## Post-release updates and draft

!!! spec "Not part of MCP specification 2026-07-28"
    The updates below merged after 2026-07-28 and are not in a dated core specification release. Track them in the [draft changelog](https://modelcontextprotocol.io/specification/draft/changelog) and [extensions overview](https://modelcontextprotocol.io/extensions/overview) ahead of the 2027-03-30 target release.

These post-release extension updates and draft changes were checked on 2026-11-26.

| Date | Change | Reference | Guide pages |
|---|---|---|---|
| 2026-10-23 | Published the dated 2026-07-28 revision of the Stable `io.modelcontextprotocol/enterprise-managed-authorization` extension using Identity Assertion JWT Authorization Grants (ID-JAG). | [Enterprise-Managed Authorization](https://modelcontextprotocol.io/extensions/auth/enterprise-managed-authorization) | [Enterprise patterns](adoption/enterprise-patterns.md), [Extensions governance](adoption/extensions-governance.md) |
| 2026-10-29 | Defined the Experimental, Beta, and Stable MCP extension lifecycle stages, with extensions disabled by default at every stage. | [SEP-3392](https://modelcontextprotocol.io/seps/3392-extension-lifecycle) | [Extensions governance](adoption/extensions-governance.md) |
| 2026-11-06 | Restored the optional `_meta` field on `CreateMessageRequestParams`, `ElicitRequestFormParams`, `ElicitRequestURLParams`, `ElicitResult`, and `ListRootsResult` in the draft specification. | PR #3469 | None yet (draft only) |
| 2026-11-09 | Updated the draft CIMD reference from draft `-00` to draft `-03` as mandatory for implementations supporting CIMD. Released 2026-07-28 text still cites `-00`. | [Draft changelog](https://modelcontextprotocol.io/specification/draft/changelog) | [[risk:MCP07]] |
| 2026-11-19 | Added the Beta Events extension. | SEP-3415 | [Extensions governance](adoption/extensions-governance.md) |

As of 2026-11-26, Stable extensions are OAuth Client Credentials, Enterprise-Managed Authorization, and MCP Apps. Beta extensions are Tasks (`Beta, to Core`), Skills, Server Cards, and Events.

## MCP specification 2025-11-25

Read the [2025-11-25 changelog](https://modelcontextprotocol.io/specification/2025-11-25/changelog) for the full release published on 2025-11-25. MCP specification 2025-11-25 introduced these security changes:

- **Authorization and discovery.** This revision recommended CIMD (SEP-991, PR #1296), added incremental scope consent through `WWW-Authenticate` challenges (SEP-835) and OpenID Connect Discovery (PR #797), aligned RFC 9728 Protected Resource Metadata (PRM) discovery (SEP-985), and required explicit PKCE `S256` and `code_challenge_methods_supported` verification. Covered in [[risk:MCP07]].
- **Origin enforcement and transport.** Streamable HTTP MCP servers must return HTTP 403 Forbidden for invalid `Origin` headers (PR #1439). This revision also added SSE polling and resumption (SEP-1699), which 2026-07-28 later removed. Covered in [[risk:MCP07]] and [Deployment architecture](adoption/deployment-architecture.md).
- **Elicitation, sampling, and tasks.** The specification added URL-mode elicitation (SEP-1036), added tool calling in sampling (SEP-1577), soft-deprecated two `includeContext` values, and introduced experimental core tasks (SEP-1686), which moved to an MCP extension in 2026-07-28. Covered in [[risk:MCP01]], [[risk:MCP06]], and [Development best practices](adoption/development-best-practices.md).
- **Schema dialect and validation errors.** JSON Schema 2020-12 became the default schema dialect (SEP-1613), and input validation errors became tool execution errors (SEP-1303). Covered in [Development best practices](adoption/development-best-practices.md).
- **Security guidance and extensions.** Security Best Practices added local server compromise and scope minimization guidance (SEP-1024). The release announcement also introduced OAuth Client Credentials (SEP-1046) and Enterprise-Managed Authorization (SEP-990). Covered in [[risk:MCP02]] and [Enterprise patterns](adoption/enterprise-patterns.md).

## MCP specification 2025-06-18

Read the [2025-06-18 changelog](https://modelcontextprotocol.io/specification/2025-06-18/changelog) for the full release published on 2025-06-18. MCP specification 2025-06-18 introduced these security changes:

- **OAuth resource server model.** MCP servers became OAuth 2.1 resource servers using RFC 9728 Protected Resource Metadata (PR #338), and MCP clients had to implement RFC 8707 resource indicators (PR #734). Covered in [[risk:MCP07]] and [[risk:MCP01]].
- **Token protections and security guidance.** The new Security Best Practices page banned token passthrough and documented confused deputy and session hijacking attacks. The revision also required PKCE and required authorization servers to rotate refresh tokens for public clients. Covered in [[risk:MCP01]] and [[risk:MCP07]].
- **Protocol version header and batching removal.** The revision required the `MCP-Protocol-Version` HTTP header (PR #548) and removed JSON-RPC batching (PR #416). Covered in [Deployment architecture](adoption/deployment-architecture.md).
- **Elicitation secret rule.** This revision introduced elicitation (PR #382) and prohibited MCP servers from using it to request sensitive information. Since 2025-11-25, that rule applies to form mode, and secrets use URL mode. Covered in [[risk:MCP01]] and [[risk:MCP06]].

## MCP specification 2025-03-26

Read the [2025-03-26 changelog](https://modelcontextprotocol.io/specification/2025-03-26/changelog) for the full release published on 2025-03-26. MCP specification 2025-03-26 introduced these security changes:

- **OAuth 2.1 authorization.** HTTP-based MCP servers gained an OAuth 2.1 authorization framework (PR #133). Covered in [[risk:MCP07]].
- **Streamable HTTP and Origin validation.** Streamable HTTP with `Mcp-Session-Id` replaced the legacy HTTP plus Server-Sent Events transport (PR #206). MCP servers kept the MCP specification 2024-11-05 requirement to validate the `Origin` header against DNS rebinding. Covered in [[risk:MCP07]], [Deployment architecture](adoption/deployment-architecture.md), and [Migration guidance](adoption/migration-guidance.md).
- **Tool annotations and batching.** Tool annotations (PR #185) were added, and MCP clients must treat them as untrusted unless they come from trusted servers. This revision also added JSON-RPC batching (PR #228), which 2025-06-18 later removed. Covered in [[risk:MCP03]].

## Guide changes

### 2026-11-26

This revision updates the guide for MCP specification 2026-07-28, the OWASP MCP Top 10, 2025 edition, and current Microsoft Azure services:

- **MCP specification 2026-07-28 alignment.** All 10 risk pages, all adoption pages, and the security review skill now cover stateless Streamable HTTP, `server/discover`, opaque state handles, MRTR, `Mcp-Method` and `Mcp-Name` headers, `ttlMs` and `cacheScope`, RFC 9207 `iss` validation, credential binding, and deprecation windows.
- **OWASP MCP Top 10 and crosswalk updates.** Every risk page now includes mitigations from the upstream prevention lists. [[risk:MCP03]] adds the 5 static tool-poisoning indicators and client-side tool risk gating, and [[risk:MCP06]] documents its title history (`Intent Flow Subversion` and `Prompt Injection via Contextual Payloads`). The new maintainer [OWASP framework crosswalk](mcp/crosswalk.md) maps MCP01 through MCP10 to OWASP Top 10 for LLM Applications 2025, OWASP Top 10 for LLM Applications 2026, and OWASP Top 10 for Agentic Applications 2026.
- **Coverage and structure changes.** Coverage levels changed from the prior home table. MCP05 and MCP06 moved from Full to Partial, and MCP03 and MCP09 moved from New guidance to Partial. [Development best practices](adoption/development-best-practices.md) and [Enterprise patterns](adoption/enterprise-patterns.md) now split into subpages, [Adoption overview](adoption/index.md) joins the navigation, and the reference architecture diagram moves to the [OWASP MCP Top 10 hub](mcp/index.md).
- **Verified Azure service guidance and status badges.** Dated status badges sourced from shared data files replace static status labels. New guidance covers Azure AI Gateway, Microsoft Entra Agent ID, Microsoft Foundry Toolboxes and Browser Automation, Azure MCP Server 3.0.0 tool scoping, built-in Azure Policy definitions for Foundry MCP endpoints, Windows on-device MCP containment, and platform limits for Azure API Management, Azure Functions, Azure Container Apps, and Azure App Service.
- **New reference and onboarding pages.** The site adds [Start here](start/index.md), [Minimum safe baseline](start/baseline.md), [Glossary](glossary.md), [Azure services](mcp/azure-services.md), [MCP security incidents](mcp/incidents.md), [Extensions governance](adoption/extensions-governance.md), [Security review skill](tools/security-review-skill.md), and this What's new page.
- **Checked implementation samples and diagrams.** All 10 risk pages now include checked Kusto queries, alongside Bicep, API Management policy, Python, and Azure Policy samples where they apply. Responsive inline SVG attack and solution diagrams replace static images, and [Workshop](workshop/index.md) adds camp-to-risk mappings and the protocol version note for the Sherpa labs.

