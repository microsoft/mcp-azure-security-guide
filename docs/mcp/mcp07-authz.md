# MCP07: Insufficient Authentication & Authorization

### Azure Implementation: FULL

![MCP07 Scenario](../images/mcp07-scenario.webp)

!!! tip "Real-World Scenario: The Wrong Audience"

    A company runs two MCP servers: one for HR (with access to employee data) and one for Finance (with access to accounting systems). Both use OAuth tokens from the same identity provider. An attacker obtains a valid token intended for the HR server through social engineering. They then present this token to the Finance server. Because the Finance server only checks that the token is valid, and not that it was issued specifically for Finance, the attacker gains unauthorized access to financial data using an HR credential.

    **Think of it like**: A concert ticket that only says “VALID TICKET” without specifying which concert. You could use a ticket for last week’s jazz concert to get into tonight’s rock show because nobody checks which event the ticket was for.

## Understanding the Risk

For remote MCP deployments, use OAuth 2.1 with Resource Indicators (RFC 8707) so tokens are issued for a specific “audience” (the intended MCP server), and servers validate that tokens were issued for them. MCP servers are peers, not interchangeable resources. Without proper audience validation, tokens issued for one MCP server can be replayed against another, resulting in unauthorized access across trust boundaries.

## The Azure Solution

![MCP07 Authz](../diagrams/mcp07.webp)

**Strong identity boundaries per MCP server**  
Each MCP server must have its own Entra ID App Registration with a unique Application ID URI. Clients must explicitly request tokens for the specific MCP server they intend to call.

**Audience validation at the gateway**  
Azure API Management validates the aud (audience) claim on every request. Tokens issued for the HR MCP server are rejected by the Finance MCP server because the audience does not match.

**Defense-in-depth token validation**  
Audience validation must occur in both APIM (first layer) and within the MCP server code (second layer). If the gateway is misconfigured or bypassed, the server still enforces authorization correctly. Authorization must also be enforced per tool or operation, not just at the server boundary.

**Protected Resource Metadata**  
MCP servers publish OAuth metadata at /.well-known/oauth-protected-resource (RFC 9728), clearly advertising required audiences and scopes. This ensures clients request correctly scoped tokens and reduces accidental misconfiguration.

**Client registration**  
[Client ID Metadata Documents (CIMD)](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration) became the recommended client registration method in Model Context Protocol (MCP) specification 2025-11-25 under Specification Enhancement Proposal SEP-991. MCP specification 2026-07-28 deprecates Dynamic Client Registration (DCR), with earliest removal in the first revision released on or after 2027-07-28.

Microsoft Entra ID supports [Client ID Metadata Documents](https://learn.microsoft.com/en-us/entra/agent-id/client-id-metadata-documents) in public preview (checked 2026-11-26), with no service-level agreement and not for production use. To configure it, publish Protected Resource Metadata (PRM) with `authorization_servers` set to `https://login.microsoftonline.com/{tenant}/oauth21/2026-08` (or `organizations`). The standard `/v2.0` endpoint does not select CIMD. The MCP client hosts a JSON metadata document at an HTTPS URL with `client_id` equal to that URL and `token_endpoint_auth_method` set to `none`. Before sending a CIMD client ID, the client checks `client_id_metadata_document_supported`, then completes the authorization code flow with PKCE `S256`. Client secrets and `private_key_jwt` are not supported in preview.

Entra ID does not provide a tenant-managed domain allowlist or blocklist for CIMD URLs. Control which clients can connect through [Entra ID consent policies and admin-added clients](https://learn.microsoft.com/en-us/entra/agent-id/manage-client-id-metadata-document-clients). For a strict posture, block user consent to unverified apps and add each approved CIMD client by URL in the Microsoft Entra admin center (**Entra ID** > **Agents** > **Agent identities** > **Add agent identity**) or with `POST /beta/servicePrincipals/microsoft.graph.agentIdentity` using `clientIdMetadataDocumentUrl`. Under the default consent posture, users can grant only `openid` and `User.Read`.

Because CIMD uses a user-present delegated flow with no client credentials, [Conditional Access](https://learn.microsoft.com/en-us/entra/identity/conditional-access/agent-id) evaluates the signed-in user's policies. A Conditional Access policy targeting an agent identity does not cover requests made on behalf of a user. CIMD identities still appear in agent inventory, audit logs, and sign-in logs, while app management policies do not cover CIMD metadata.

**Network isolation as a backstop**  
Even with a valid token, network isolation limits who can reach the MCP server:

- MCP servers have no public IP addresses
- Servers are reachable only through APIM
- NSG rules allow inbound traffic exclusively from the APIM subnet
- Stolen tokens cannot be used directly from the internet

This combines identity validation and network enforcement for true defense-in-depth.

**Key Takeaways**:

- Create a separate Entra ID App Registration for each MCP server
- Configure APIM to validate the ‘aud’ claim matches the specific server
- Deploy MCP servers in private subnets with no public Ips
- Use NSGs to allow inbound traffic only from APIM subnet
- Also validate JWT audience inside your MCP server code (defense-in-depth)
---

## Next Steps

- **Related risks**: [MCP01: Token Mismanagement](mcp01-token-mismanagement.md) | [MCP02: Privilege Escalation](mcp02-privilege-escalation.md)
- **Monitoring**: [MCP08: Lack of Audit & Telemetry](mcp08-telemetry.md) to track authentication failures
- **Strategic guidance**: [Enterprise Patterns & Lessons Learned](../adoption/enterprise-patterns.md#the-identity-and-governance-challenge) for identity architecture patterns
- **Back to**: [OWASP MCP Top 10](../index.md#owasp-mcp-top-10)