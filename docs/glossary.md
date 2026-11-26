---
summary: "Definitions of Model Context Protocol (MCP), OWASP, OAuth, and Azure security terms used in this guide."
icon: book-open-variant
---

# Glossary

Look up protocol, OAuth, OWASP, and Azure security terms. Each entry links to the primary page that covers that topic.

## Agent identity blueprint

A template in Microsoft Entra Agent ID that stores credentials and settings for one or more agent identities. A Conditional Access policy assigned to a blueprint applies to every agent identity created from it. Status: [[cap:entra-agent-id-platform]]. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Agent-to-Agent (A2A) protocol

A protocol for delegating tasks between autonomous agents rather than connecting a model to tools as Model Context Protocol (MCP) does. Inter-agent communication risks map to OWASP `ASI07`, and Microsoft Foundry supports A2A protocol 1.0. Status: [[cap:foundry-a2a-v1]]. See [When to use MCP](adoption/when-to-use-mcp.md).

## Agentic Security Initiative (ASI)

The OWASP initiative and item prefix (`ASI01` through `ASI10`) for the OWASP Top 10 for Agentic Applications 2026, published 2025-12-09. OWASP defines ASI as both Agentic Security Initiative and Agentic Security Item. See [OWASP framework crosswalk](mcp/crosswalk.md).

## Audience (`aud`) claim validation

The check an MCP server runs to verify that an incoming OAuth access token's `aud` claim matches that server. MCP specification 2026-07-28 requires audience validation alongside RFC 8707 resource indicators so a token issued for one server cannot be replayed at another. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Client ID Metadata Documents (CIMD)

An OAuth client registration method in which the client uses an HTTPS URL as its `client_id` and hosts a JSON metadata document at that URL. MCP specification 2025-11-25 recommended CIMD, and specification 2026-07-28 deprecated Dynamic Client Registration in its favor. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Confused deputy

An attack that tricks a privileged MCP server or proxy into using its own authority or a forwarded token for an unauthorized caller. Reject token passthrough and validate every incoming token's audience to block this attack. An MCP proxy server that uses a static client ID must get user consent for each dynamically registered client. See [MCP01: Token Mismanagement and Secret Exposure](mcp/mcp01-token-mismanagement.md).

## Cryptographic Bill of Materials (CBOM)

An inventory of the cryptographic algorithms, keys, certificates, and libraries that an MCP server and its dependencies use. OWASP MCP04 recommends maintaining both a Software Bill of Materials (SBOM) and a CBOM for supply chain visibility. See [MCP04: Software Supply Chain Attacks and Dependency Tampering](mcp/mcp04-supply-chain.md).

## Data Security Posture Management (DSPM)

The Microsoft Purview capability that monitors data security posture across AI applications and agents. It supersedes DSPM for AI (classic). Status: [[cap:purview-dspm]]. See [MCP10: Context Injection and Over-Sharing](mcp/mcp10-context-oversharing.md).

## Dynamic Client Registration (DCR)

An OAuth 2.0 mechanism that lets an MCP client register with an authorization server at runtime through a `registration_endpoint`. MCP specification 2026-07-28 deprecated DCR in favor of Client ID Metadata Documents. The earliest removal is the first revision released on or after 2027-07-28. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Elicitation

An MCP client feature that lets an MCP server request input from the user. In MCP specification 2026-07-28, the MCP server requests input through Multi Round-Trip Requests. MCP servers must use URL mode, not form mode, to collect secrets. See [MCP06: Intent Flow Subversion](mcp/mcp06-prompt-injection.md).

## Enterprise-Managed Authorization (EMA)

A Stable MCP extension that connects an enterprise identity provider to an MCP server's authorization server through an Identity Assertion JWT Authorization Grant (ID-JAG). No Microsoft documentation confirms that Microsoft Entra ID issues ID-JAGs. Status: [[cap:entra-ema-id-jag]]. See [Identity and governance](adoption/enterprise/identity-and-governance.md) and [Extensions governance](adoption/extensions-governance.md).

## Extension stages

Three lifecycle stages for optional MCP extensions advertised in the `extensions` capability field: Experimental, Beta, and Stable. `SEP-3392`, merged on 2026-10-29 after the 2026-07-28 release, defines these stages. Under them, Enterprise-Managed Authorization is Stable and MCP Tasks is Beta. See [Extensions governance](adoption/extensions-governance.md).

## Identity Assertion JWT Authorization Grant (ID-JAG)

A JWT that an enterprise identity provider issues through RFC 8693 token exchange. The MCP client presents it to the MCP server's authorization server as an RFC 7523 JWT bearer grant. ID-JAG is an IETF Internet-Draft, and no Microsoft documentation confirms that Microsoft Entra ID issues ID-JAGs. Status: [[cap:entra-ema-id-jag]]. See [Identity and governance](adoption/enterprise/identity-and-governance.md).

## MCP client

The protocol client inside an MCP host that maintains a connection to an MCP server, runs OAuth flows, and forwards tool calls and results. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## MCP host

The AI application or IDE that coordinates the language model, manages one or more MCP clients, and enforces user consent. See [MCP03: Tool Poisoning](mcp/mcp03-tool-poisoning.md).

## MCP Secure (MCPS)

An open-source cryptographic envelope around JSON-RPC listed as an OWASP recommended control. It is a single-vendor contribution, is not part of the MCP specification, and does not address MCP05 or MCP10. See [OWASP framework crosswalk](mcp/crosswalk.md).

## MCP server

The local process or remote service that exposes tools, resources, and prompts over MCP. This guide requires remote MCP servers to authenticate and authorize every request (`MCP-01`). See [Deployment architecture](adoption/deployment-architecture.md).

## Mix-up attack

An OAuth attack in which a compromised or malicious authorization server tricks an MCP client into sending an authorization code from an honest authorization server to the wrong token endpoint. MCP specification 2026-07-28 mitigates mix-up attacks with RFC 9207 issuer (`iss`) validation and issuer-bound client credentials. MCP clients must validate any `iss` parameter present in the response and reject responses missing `iss` when the authorization server advertises `authorization_response_iss_parameter_supported: true`. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Multi Round-Trip Requests (MRTR)

The stateless request pattern in MCP specification 2026-07-28 (`SEP-2322`) that replaces server-initiated requests. An MCP server returns an `InputRequiredResult` on `tools/call`, `prompts/get`, or `resources/read`, and the MCP client retries the call with `inputResponses`. See [MCP06: Intent Flow Subversion](mcp/mcp06-prompt-injection.md) and [What's new](whats-new.md).

## On-Behalf-Of (OBO) flow

The Microsoft Entra ID OAuth 2.0 flow (`urn:ietf:params:oauth:grant-type:jwt-bearer`) that lets a middle-tier MCP server exchange a validated incoming user token for a new token scoped to a downstream API. Use OBO instead of token passthrough whenever an MCP server calls downstream services for a signed-in user. Status: [[cap:entra-obo]]. See [MCP01: Token Mismanagement and Secret Exposure](mcp/mcp01-token-mismanagement.md).

## Proof Key for Code Exchange (PKCE)

An OAuth mechanism defined in RFC 7636 that binds an authorization code to the client that requested it. MCP clients must implement PKCE and use the `S256` method when technically capable. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Protected Resource Metadata (PRM)

An RFC 9728 metadata document that an MCP server publishes as an OAuth resource server. It tells MCP clients which authorization servers issue valid access tokens for that resource. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Resource Indicators (RFC 8707)

The OAuth `resource` parameter that MCP clients must send in authorization and token requests so the authorization server binds the access token to the target MCP server's audience. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Sampling

An MCP capability that lets an MCP server ask the MCP client for a language model completion. MCP specification 2026-07-28 deprecated sampling under `SEP-2577`. The earliest removal is the first revision released on or after 2027-07-28, so migrate by calling LLM provider APIs directly. See [Migration guidance](adoption/migration-guidance.md).

## Software Bill of Materials (SBOM)

A machine-readable inventory of the packages, libraries, and dependencies built into an MCP server. OWASP MCP04 recommends generating and verifying SBOMs alongside signed components. See [MCP04: Software Supply Chain Attacks and Dependency Tampering](mcp/mcp04-supply-chain.md).

## Specification Enhancement Proposal (SEP)

A numbered design proposal (`SEP-NNNN`) that the Model Context Protocol project uses to specify protocol changes, deprecations, and extensions. See [What's new](whats-new.md).

## State handle

An opaque identifier that an MCP server mints to track state across requests because MCP specification 2026-07-28 has no protocol-level sessions. MCP servers must not treat possession of an opaque state handle as authentication and should bind each handle to the authenticated principal. See [MCP10: Context Injection and Over-Sharing](mcp/mcp10-context-oversharing.md).

## stdio

The local MCP transport in which an MCP host starts an MCP server as a child process and exchanges JSON-RPC messages over standard input and standard output. See [Deployment architecture](adoption/deployment-architecture.md).

## Streamable HTTP

The HTTP transport for remote MCP servers. It replaced HTTP plus Server-Sent Events in MCP specification 2025-03-26 and is stateless starting in specification 2026-07-28. MCP clients send JSON-RPC requests over HTTP POST with `MCP-Protocol-Version` and `Mcp-Method` headers. See [Deployment architecture](adoption/deployment-architecture.md).

## Token passthrough

Forwarding an MCP client's incoming access token unchanged from an MCP server to a downstream API. The MCP specification prohibits token passthrough because it breaks audience validation and enables confused deputy attacks. See [MCP01: Token Mismanagement and Secret Exposure](mcp/mcp01-token-mismanagement.md).

## Tool poisoning

Embedding hidden instructions in a tool's description, schema, or metadata so a language model follows attacker directions instead of the user's intent. See [MCP03: Tool Poisoning](mcp/mcp03-tool-poisoning.md).

## Write-Once, Read-Many (WORM) storage

Immutable storage that prevents modifying or deleting audit logs once written. OWASP MCP08 pairs append-only or WORM storage with HMAC or SHA-256 hashing for tamper-evident logging. See [MCP08: Lack of Audit and Telemetry](mcp/mcp08-telemetry.md).

## Azure service abbreviations

This guide uses full Azure product names in prose instead of informal abbreviations. Use this table to match common shorthand to the canonical names in [Azure services](mcp/azure-services.md):

| Abbreviation | Canonical name in this guide |
|---|---|
| AAD, Azure AD | Microsoft Entra ID |
| ACA | Azure Container Apps |
| AKV | Azure Key Vault |
| ALA | Azure Monitor Log Analytics |
| APIC | Azure API Center |
| APIM | Azure API Management |
| ARG | Azure Resource Graph |
| MDC | Microsoft Defender for Cloud |
| MSI | managed identities for Azure resources |
| NSG | network security group |
| PE | Azure Private Link private endpoint |
| VNet, VNET | Azure Virtual Network |
