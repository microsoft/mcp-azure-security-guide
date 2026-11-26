---
summary: "Security changes across Model Context Protocol specification releases from 2025-03-26 through 2026-07-28, post-release draft updates, and dated guide revisions."
icon: history
---

# What's new

The latest stable protocol revision is [Model Context Protocol (MCP) specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28), published on 2026-07-28 after a release candidate on 2026-05-29. No newer revision or release candidate exists as of 2026-11-26. [SEP-3398](https://modelcontextprotocol.io/seps/3398-release-cycle-updates) (a Specification Enhancement Proposal) sets a March and September release cadence. The next revision is targeted for 2027-03-30, followed by 2027-09-28.

## MCP specification 2026-07-28

Published 2026-07-28. Read the [2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) and [deprecated features registry](https://modelcontextprotocol.io/specification/2026-07-28/deprecated).

!!! spec "Breaking changes in 2026-07-28"
    MCP specification 2026-07-28 removes protocol-level sessions, the `Mcp-Session-Id` header, and the `initialize` handshake (SEP-2567, SEP-2575). Every request carries `_meta["io.modelcontextprotocol/protocolVersion"]` and `_meta["io.modelcontextprotocol/clientCapabilities"]`, and every MCP server must implement `server/discover`.

The sections below map security changes in MCP specification 2026-07-28 to the guide pages that cover them.

### Stateless protocol and state handles

Removed protocol-level sessions, `Mcp-Session-Id`, `initialize`, `ping`, `logging/setLevel`, `notifications/roots/list_changed`, and Server-Sent Events (SSE) resumability. Required `server/discover`, HTTP 400 with `-32022` on version mismatch, and per-request `_meta["io.modelcontextprotocol/protocolVersion"]` and `_meta["io.modelcontextprotocol/clientCapabilities"]` fields. Servers should return HTTP 405 on `GET` and `DELETE` and ignore `Mcp-Session-Id` and `Last-Event-ID`. `subscriptions/listen` replaces the `GET` stream, and opaque state handles must not act as authentication.

Reference: SEP-2567, SEP-2575.

Covered in: [[risk:MCP01]], [[risk:MCP10]], [Migration guidance](adoption/migration-guidance.md), [Deployment architecture](adoption/deployment-architecture.md).

### Request metadata headers

Required `Mcp-Method` on all requests, `MCP-Protocol-Version` matching `_meta["io.modelcontextprotocol/protocolVersion"]`, and `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get`, and carrying the task ID on `tasks/get`, `tasks/update`, and `tasks/cancel` when the Tasks extension is enabled. Primitive `inputSchema` properties may map to `Mcp-Param-*` headers with `x-mcp-header` (no secrets or personal data). Servers must reject header and body mismatches with HTTP 400 and `-32020` (`HeaderMismatch`).

Reference: SEP-2243.

Covered in: [[risk:MCP02]], [Deployment architecture](adoption/deployment-architecture.md), [Security review skill](tools/security-review-skill.md).

### Multi Round-Trip Requests (MRTR)

Replaced server-initiated Sampling, elicitation, and Roots calls with `InputRequiredResult` and `inputResponses` retries on `tools/call`, `prompts/get`, and `resources/read`. Replaced `elicitationId` and `notifications/elicitation/complete` with an opaque `requestState` string whose integrity servers must protect when it affects authorization, resource access, or business logic. Retired `-32042`.

Reference: SEP-2322.

Covered in: [[risk:MCP01]], [[risk:MCP06]], [[risk:MCP08]].

### Authorization and DCR deprecation

Deprecated Dynamic Client Registration (DCR). Authorization servers should return RFC 9207 `iss`, and must advertise `authorization_response_iss_parameter_supported` when they do. MCP clients must apply RFC 9207 Section 2.4 before sending an authorization code. That check rejects a missing `iss` only when the server advertises support. Clients must also bind pre-registered and DCR credentials to the issuing authorization server and send `application_type` during legacy DCR. Servers should not advertise `offline_access` in `WWW-Authenticate` or `scopes_supported`.

Reference: PR #2858, SEP-2468, SEP-2352, SEP-837, SEP-2207.

Covered in: [[risk:MCP07]], [Migration guidance](adoption/migration-guidance.md), [Security review skill](tools/security-review-skill.md).

### Cache control metadata

Required `ttlMs` and `cacheScope` (`public` or `private`) on complete results from `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, and `resources/read`. `tools/call` results do not carry these fields. Retries with `inputResponses` or `requestState` must not be cached, and `cacheScope` is not an access control mechanism.

Reference: SEP-2549, PR #2855.

Covered in: [[risk:MCP10]], [Migration guidance](adoption/migration-guidance.md), [Security review skill](tools/security-review-skill.md).

### Schema safety and tool order

Allowed any JSON Schema 2020-12 keyword, prohibited automatic dereferencing of network `$ref` URIs, and recommended bounds on schema composition. Recommended deterministic `tools/list` order to support client and prompt caching.

Reference: SEP-2106, PR #2516.

Covered in: [[risk:MCP03]], [Development best practices](adoption/development-best-practices.md), [Security review skill](tools/security-review-skill.md).

### Errors and trace context

Required `resultType` on results, moved resource-not-found from `-32002` to `-32602`, and reserved `-32020` through `-32099` for MCP errors. Reserved `_meta` keys `traceparent`, `tracestate`, and `baggage` for W3C Trace Context and Baggage formats when present.

Reference: SEP-2322, SEP-2164, SEP-414.

Covered in: [[risk:MCP08]], [Development best practices](adoption/development-best-practices.md).

### Extensions and Tasks

Added the `extensions` capability field in `_meta["io.modelcontextprotocol/clientCapabilities"].extensions` and moved Tasks into `io.modelcontextprotocol/tasks`. Required unguessable task IDs and per-request authentication and authorization on every task request, and removed `tasks/list`.

Reference: SEP-2133, SEP-2663.

Covered in: [Extensions governance](adoption/extensions-governance.md), [Development best practices](adoption/development-best-practices.md), [Security review skill](tools/security-review-skill.md).

### Feature lifecycle and deprecations

Established the deprecation policy and deprecated Roots, Sampling, Logging, and DCR (eligible for removal in the first revision on or after 2027-07-28, or after 90 days for an active security risk). Reclassified HTTP plus Server-Sent Events as deprecated with removal eligibility three months after SEP-2596 merged on 2026-05-18, so it is eligible for removal now.

Reference: SEP-2596, SEP-2577.

Covered in: [Migration guidance](adoption/migration-guidance.md), [Deployment architecture](adoption/deployment-architecture.md), [Extensions governance](adoption/extensions-governance.md).

### Security best practices

Replaced Session Hijacking with State Handle Hijacking in [Security Best Practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices). Added guidance on server-side request forgery (SSRF), OAuth URL validation (rejecting `javascript:`, `data:`, and `file:` schemes and never opening URLs through a shell), stdio proxies, mix-up attacks, localhost redirect impersonation, and Client ID Metadata Documents (CIMD) trust. Added [Local Server Security](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/local-server-security) on 2026-07-29.

Reference: Docs update.

Covered in: [[risk:MCP05]], [[risk:MCP07]], [[risk:MCP10]], [Deployment architecture](adoption/deployment-architecture.md).

## Post-release updates and draft

!!! spec "Not part of MCP specification 2026-07-28"
    The updates below merged after 2026-07-28 and are not in a dated core specification release. Track them in the [draft changelog](https://modelcontextprotocol.io/specification/draft/changelog) and [extensions overview](https://modelcontextprotocol.io/extensions/overview) ahead of the 2027-03-30 target release.

The table below lists post-release extension updates and draft changes checked on 2026-11-26.

| Date | Change | Reference | Guide pages |
|---|---|---|---|
| 2026-10-23 | Published the dated 2026-07-28 revision of the Stable `io.modelcontextprotocol/enterprise-managed-authorization` extension, where the enterprise identity provider issues an Identity Assertion JWT Authorization Grant (ID-JAG) through RFC 8693 token exchange. The client then presents the ID-JAG to the MCP server's authorization server as an RFC 7523 JWT bearer grant. | [Enterprise-Managed Authorization](https://modelcontextprotocol.io/extensions/auth/enterprise-managed-authorization) | [Enterprise patterns](adoption/enterprise-patterns.md), [Extensions governance](adoption/extensions-governance.md) |
| 2026-10-29 | Defined three MCP extension lifecycle stages (Experimental, Beta, and Stable). Extensions stay disabled by default at every stage. As of 2026-11-26, Stable extensions are OAuth Client Credentials, Enterprise-Managed Authorization, and MCP Apps. Beta extensions are Tasks (`Beta, to Core`), Skills, Server Cards, and Events. | [SEP-3392](https://modelcontextprotocol.io/seps/3392-extension-lifecycle) | [Extensions governance](adoption/extensions-governance.md) |
| 2026-11-06 | Restored the optional `_meta` field on `CreateMessageRequestParams`, `ElicitRequestFormParams`, `ElicitRequestURLParams`, `ElicitResult`, and `ListRootsResult` in the draft specification. | PR #3469 | [Development best practices](adoption/development-best-practices.md) |
| 2026-11-09 | Updated the draft CIMD reference from draft `-00` to draft `-03` as mandatory for implementations supporting CIMD. Released 2026-07-28 text still cites `-00`. | [Draft changelog](https://modelcontextprotocol.io/specification/draft/changelog) | [[risk:MCP07]] |
| 2026-11-19 | Added the Beta Events extension. | SEP-3415 | [Extensions governance](adoption/extensions-governance.md) |

## MCP specification 2025-11-25

Published 2025-11-25. Read the [2025-11-25 changelog](https://modelcontextprotocol.io/specification/2025-11-25/changelog).

The list below summarizes the security changes introduced in MCP specification 2025-11-25:

- **Authorization and discovery.** Recommended CIMD (SEP-991, PR #1296), added incremental scope consent via `WWW-Authenticate` challenges (SEP-835), added OpenID Connect Discovery (PR #797), aligned RFC 9728 Protected Resource Metadata (PRM) discovery (SEP-985), and added explicit PKCE `S256` and `code_challenge_methods_supported` verification requirements. Covered in [[risk:MCP07]].
- **Origin enforcement and transport.** Required HTTP 403 Forbidden responses for invalid `Origin` headers on Streamable HTTP (PR #1439) and added SSE polling and resumption (SEP-1699, removed in 2026-07-28). Covered in [[risk:MCP07]] and [Deployment architecture](adoption/deployment-architecture.md).
- **Elicitation, Sampling, and Tasks.** Added URL-mode elicitation (SEP-1036), added tool calling in Sampling (SEP-1577), soft-deprecated two `includeContext` values, and introduced experimental core tasks (SEP-1686, moved to an extension in 2026-07-28). Covered in [[risk:MCP01]], [[risk:MCP06]], and [Development best practices](adoption/development-best-practices.md).
- **Schema dialect and validation errors.** Made JSON Schema 2020-12 the default schema dialect (SEP-1613) and turned input validation errors into tool execution errors (SEP-1303). Covered in [Development best practices](adoption/development-best-practices.md).
- **Security guidance and extensions.** Added local server compromise and scope minimization to Security Best Practices (SEP-1024) and announced OAuth Client Credentials (SEP-1046) and Enterprise-Managed Authorization (SEP-990) in the release announcement. Covered in [[risk:MCP02]] and [Enterprise patterns](adoption/enterprise-patterns.md).

## MCP specification 2025-06-18

Published 2025-06-18. Read the [2025-06-18 changelog](https://modelcontextprotocol.io/specification/2025-06-18/changelog).

The list below summarizes the security changes introduced in MCP specification 2025-06-18:

- **OAuth resource server model.** Classified MCP servers as OAuth 2.1 resource servers using RFC 9728 Protected Resource Metadata (PR #338) and required MCP clients to implement RFC 8707 resource indicators (PR #734). Covered in [[risk:MCP07]] and [[risk:MCP01]].
- **Token protections and security guidance.** Published the Security Best Practices page that bans token passthrough and documents confused deputy and session hijacking attacks. Required PKCE and required authorization servers to rotate refresh tokens for public clients. Covered in [[risk:MCP01]] and [[risk:MCP07]].
- **Protocol version header and batching removal.** Required the `MCP-Protocol-Version` HTTP header (PR #548) and removed JSON-RPC batching (PR #416). Covered in [Deployment architecture](adoption/deployment-architecture.md).
- **Elicitation secret rule.** Introduced elicitation (PR #382) with the rule that servers must not use elicitation to request sensitive information. Since 2025-11-25, the rule names form mode, and secrets go through URL mode. Covered in [[risk:MCP01]] and [[risk:MCP06]].

## MCP specification 2025-03-26

Published 2025-03-26. Read the [2025-03-26 changelog](https://modelcontextprotocol.io/specification/2025-03-26/changelog).

The list below summarizes the security changes introduced in MCP specification 2025-03-26:

- **OAuth 2.1 authorization.** Introduced the OAuth 2.1 authorization framework for HTTP-based MCP servers (PR #133). Covered in [[risk:MCP07]].
- **Streamable HTTP and Origin validation.** Replaced the legacy HTTP plus Server-Sent Events transport with Streamable HTTP and `Mcp-Session-Id` (PR #206). Kept the requirement from MCP specification 2024-11-05 that servers validate the `Origin` header to prevent DNS rebinding. Covered in [[risk:MCP07]], [Deployment architecture](adoption/deployment-architecture.md), and [Migration guidance](adoption/migration-guidance.md).
- **Tool annotations and batching.** Added tool annotations (PR #185), which MCP clients must treat as untrusted unless they come from trusted servers, and added JSON-RPC batching (PR #228, removed in 2025-06-18). Covered in [[risk:MCP03]].

## Guide changes

### 2026-11-26

This revision updates the guide for MCP specification 2026-07-28, upstream OWASP MCP Top 10, 2025 edition updates, and current Microsoft Azure services.

The list below summarizes what changed for readers:

- **MCP specification 2026-07-28 alignment.** Updated all ten risk pages, all adoption pages, and the security review skill for stateless Streamable HTTP, `server/discover`, opaque state handles, MRTR, `Mcp-Method` and `Mcp-Name` headers, `ttlMs` and `cacheScope`, RFC 9207 `iss` validation, credential binding, and deprecation windows.
- **OWASP MCP Top 10 and crosswalk updates.** Compared each risk page with the upstream prevention lists and added the missing mitigations, added the five static tool-poisoning indicators and client-side tool risk gating in [[risk:MCP03]], documented the [[risk:MCP06]] title history (`Intent Flow Subversion` and `Prompt Injection via Contextual Payloads`), and published a maintainer [OWASP framework crosswalk](mcp/crosswalk.md) that maps MCP01 through MCP10 to OWASP Top 10 for LLM Applications 2025, OWASP Top 10 for LLM Applications 2026, and OWASP Top 10 for Agentic Applications 2026.
- **Coverage and structure changes.** Updated coverage levels from the prior home table (MCP05 and MCP06 moved from Full to Partial, and MCP03 and MCP09 moved from New guidance to Partial), split [Development best practices](adoption/development-best-practices.md) and [Enterprise patterns](adoption/enterprise-patterns.md) into subpages, added the [Adoption overview](adoption/index.md), and moved the reference architecture diagram to the [OWASP MCP Top 10 hub](mcp/index.md).
- **Verified Azure service guidance and status badges.** Replaced static status labels with dated status badges sourced from shared data files. Added guidance for Azure AI Gateway, Microsoft Entra Agent ID, Microsoft Foundry Toolboxes and Browser Automation, Azure MCP Server 3.0.0 tool scoping, built-in Azure Policy definitions for Foundry MCP endpoints, Windows on-device MCP containment, and documented platform limits for Azure API Management, Azure Functions, Azure Container Apps, and Azure App Service.
- **New reference and onboarding pages.** Added [Start here](start/index.md), [Minimum safe baseline](start/baseline.md), [Glossary](glossary.md), [MCP security incidents](mcp/incidents.md), [Extensions governance](adoption/extensions-governance.md), [Security review skill](tools/security-review-skill.md), and this What's new page.
- **Checked implementation samples and diagrams.** Added checked Bicep, API Management policy, Python, Kusto Query Language, and Azure Policy snippets on all ten risk pages. Replaced static diagrams with responsive inline SVG attack and solution diagrams, and updated [Workshop](workshop/index.md) with camp-to-risk mappings and the protocol version note for the Sherpa labs.

