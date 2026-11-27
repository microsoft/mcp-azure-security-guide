---
summary: "Definitions of Model Context Protocol (MCP), OAuth, OWASP, and Azure security terms."
icon: book-open-variant
---

# Glossary

Each entry defines a term and links to its primary page.

## Agent identity blueprint

A Microsoft Entra Agent ID template that holds credentials and settings for one or more agent identities. A blueprint's Conditional Access policies apply to every identity created from it. Status: [[cap:entra-agent-id-platform]]. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Agent-to-Agent (A2A) protocol

A protocol for task delegation between autonomous agents, unlike Model Context Protocol (MCP) between a model and tools. Inter-agent communication risks map to OWASP `ASI07`, and Microsoft Foundry supports A2A protocol 1.0. Status: [[cap:foundry-a2a-v1]]. See [When to use MCP](adoption/when-to-use-mcp.md).

## Agentic Security Initiative (ASI)

The OWASP initiative and item prefix (`ASI01` through `ASI10`) for the OWASP Top 10 for Agentic Applications 2026, published 2025-12-09. OWASP defines ASI as both Agentic Security Initiative and Agentic Security Item. See [OWASP framework crosswalk](mcp/crosswalk.md).

## Audience (`aud`) claim validation

An MCP server check that an OAuth access token's `aud` claim matches the server. MCP specification 2026-07-28 requires it with RFC 8707 resource indicators to stop cross-server token replay. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Client ID Metadata Documents (CIMD)

An OAuth registration method where a client's HTTPS URL `client_id` hosts its JSON metadata document. MCP specification 2025-11-25 recommended CIMD, and specification 2026-07-28 deprecated Dynamic Client Registration for it. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Confused deputy

An attack where an unauthorized caller tricks a privileged MCP server or proxy to use its own authority or a forwarded token. Reject token passthrough and validate token audiences. An MCP proxy with a static client ID must get user consent for each dynamically registered client. See [MCP01: Token Mismanagement and Secret Exposure](mcp/mcp01-token-mismanagement.md).

## Cryptographic Bill of Materials (CBOM)

An inventory of cryptographic algorithms, keys, certificates, and libraries in an MCP server and its dependencies. OWASP MCP04 recommends a Software Bill of Materials (SBOM) and a CBOM for supply chain visibility. See [MCP04: Software Supply Chain Attacks and Dependency Tampering](mcp/mcp04-supply-chain.md).

## Data Security Posture Management (DSPM)

The Microsoft Purview capability that monitors data security posture across AI applications and agents. It supersedes DSPM for AI (classic). Status: [[cap:purview-dspm]]. See [MCP10: Context Injection and Over-Sharing](mcp/mcp10-context-oversharing.md).

## Dynamic Client Registration (DCR)

An OAuth 2.0 flow for runtime MCP client registration at an authorization server's `registration_endpoint`. MCP specification 2026-07-28 deprecated DCR for Client ID Metadata Documents, with earliest removal in the first revision on or after 2027-07-28. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Elicitation

An MCP client feature that lets an MCP server request user input, sent through Multi Round-Trip Requests in specification 2026-07-28. MCP servers must use URL mode, not form mode, for secrets. See [MCP06: Intent Flow Subversion](mcp/mcp06-prompt-injection.md).

## Enterprise-Managed Authorization (EMA)

A Stable MCP extension that connects an enterprise identity provider to an MCP server's authorization server through an Identity Assertion JWT Authorization Grant (ID-JAG). No Microsoft documentation confirms Microsoft Entra ID issues ID-JAGs. Status: [[cap:entra-ema-id-jag]]. See [Identity and governance](adoption/enterprise/identity-and-governance.md) and [Extensions governance](adoption/extensions-governance.md).

## Extension stages

`SEP-3392`, merged 2026-10-29 after specification 2026-07-28, defines the Experimental, Beta, and Stable stages for optional MCP extensions in the `extensions` capability field. Enterprise-Managed Authorization is Stable and MCP Tasks is Beta. See [Extensions governance](adoption/extensions-governance.md).

## Identity Assertion JWT Authorization Grant (ID-JAG)

An IETF Internet-Draft JWT that an enterprise identity provider issues through RFC 8693 token exchange. The MCP client sends it to the MCP server's authorization server as an RFC 7523 JWT bearer grant. No Microsoft documentation confirms Microsoft Entra ID issues ID-JAGs. Status: [[cap:entra-ema-id-jag]]. See [Identity and governance](adoption/enterprise/identity-and-governance.md).

## MCP client

The client inside an MCP host that connects to an MCP server, runs OAuth flows, and forwards tool calls and results. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## MCP host

The AI application or IDE that coordinates the language model, manages one or more MCP clients, and enforces user consent. See [MCP03: Tool Poisoning](mcp/mcp03-tool-poisoning.md).

## MCP Secure (MCPS)

An open-source JSON-RPC cryptographic envelope listed as an OWASP recommended control. It is a single-vendor contribution outside the MCP specification and does not address MCP05 or MCP10. See [OWASP framework crosswalk](mcp/crosswalk.md).

## MCP server

The local process or remote service that exposes tools, resources, and prompts over MCP. This guide requires remote MCP servers to authenticate and authorize every request (`MCP-01`). See [Deployment architecture](adoption/deployment-architecture.md).

## Mix-up attack

An OAuth attack where a compromised or malicious authorization server makes an MCP client send an honest server's authorization code to the wrong token endpoint. MCP specification 2026-07-28 mitigates it with RFC 9207 `iss` validation and issuer-bound client credentials. MCP clients must validate any response `iss` and reject responses without `iss` when the authorization server advertises `authorization_response_iss_parameter_supported: true`. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Multi Round-Trip Requests (MRTR)

The stateless request pattern in MCP specification 2026-07-28 (`SEP-2322`) that replaces server-initiated requests. An MCP server returns an `InputRequiredResult` on `tools/call`, `prompts/get`, or `resources/read`, and the MCP client retries the call with `inputResponses`. See [MCP06: Intent Flow Subversion](mcp/mcp06-prompt-injection.md) and [What's new](whats-new.md).

## On-Behalf-Of (OBO) flow

The Microsoft Entra ID OAuth 2.0 flow (`urn:ietf:params:oauth:grant-type:jwt-bearer`) where a middle-tier MCP server exchanges a validated user token for a downstream API token. Use OBO, not token passthrough, when an MCP server calls downstream services for a signed-in user. Status: [[cap:entra-obo]]. See [MCP01: Token Mismanagement and Secret Exposure](mcp/mcp01-token-mismanagement.md).

## Proof Key for Code Exchange (PKCE)

An RFC 7636 OAuth mechanism that binds an authorization code to the client that requested it. MCP clients must implement PKCE and use `S256` when technically capable. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Protected Resource Metadata (PRM)

An RFC 9728 document an MCP server publishes as an OAuth resource server. It tells MCP clients which authorization servers issue valid access tokens for it. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Resource Indicators (RFC 8707)

The OAuth `resource` parameter MCP clients must send in authorization and token requests. The authorization server binds the token to the target MCP server's audience. See [MCP07: Insufficient Authentication and Authorization](mcp/mcp07-authz.md).

## Sampling

An MCP capability that lets an MCP server ask the MCP client for a language model completion. MCP specification 2026-07-28 deprecated sampling under `SEP-2577`, with earliest removal in the first revision on or after 2027-07-28. Call LLM provider APIs directly instead. See [Migration guidance](adoption/migration-guidance.md).

## Software Bill of Materials (SBOM)

A machine-readable inventory of packages, libraries, and dependencies in an MCP server. OWASP MCP04 recommends that teams generate and verify SBOMs with signed components. See [MCP04: Software Supply Chain Attacks and Dependency Tampering](mcp/mcp04-supply-chain.md).

## Specification Enhancement Proposal (SEP)

A numbered proposal (`SEP-NNNN`) that the Model Context Protocol project uses to specify protocol changes, deprecations, and extensions. See [What's new](whats-new.md).

## State handle

An opaque identifier an MCP server mints to track state, since specification 2026-07-28 has no protocol-level sessions. MCP servers must not treat handle possession as authentication and should bind handles to the authenticated principal. See [MCP10: Context Injection and Over-Sharing](mcp/mcp10-context-oversharing.md).

## stdio

The local MCP transport where an MCP host starts an MCP server child process and exchanges JSON-RPC messages over standard input and standard output. See [Deployment architecture](adoption/deployment-architecture.md).

## Streamable HTTP

The remote MCP HTTP transport that replaced HTTP plus Server-Sent Events in specification 2025-03-26 and became stateless in specification 2026-07-28. MCP clients send JSON-RPC over HTTP POST with `MCP-Protocol-Version` and `Mcp-Method` headers. See [Deployment architecture](adoption/deployment-architecture.md).

## Token passthrough

An anti-pattern where an MCP server forwards an MCP client's access token unchanged to a downstream API. The MCP specification prohibits it because it breaks audience validation and enables confused deputy attacks. See [MCP01: Token Mismanagement and Secret Exposure](mcp/mcp01-token-mismanagement.md).

## Tool poisoning

An attack that hides instructions in tool descriptions, schemas, or metadata so a language model follows attacker directions instead of user intent. See [MCP03: Tool Poisoning](mcp/mcp03-tool-poisoning.md).

## Write-Once, Read-Many (WORM) storage

Immutable storage that blocks edits and deletes on written audit logs. OWASP MCP08 pairs append-only or WORM storage with HMAC or SHA-256 hashes for tamper-evident logging. See [MCP08: Lack of Audit and Telemetry](mcp/mcp08-telemetry.md).

## Azure service abbreviations

Match informal abbreviations to the full canonical Azure product names in [Azure services](mcp/azure-services.md):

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
