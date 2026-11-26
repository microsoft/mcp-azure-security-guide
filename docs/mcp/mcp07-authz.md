---
risk: MCP07
---

# MCP07: Insufficient Authentication and Authorization {#mcp07-insufficient-authentication-authorization}

## Key takeaways

- Create a separate Microsoft Entra ID app registration with a unique Application ID URI for each MCP server.
- Validate the token `aud` claim and required scopes in both [[svc:apim]] and your MCP server code on every request.
- Enforce deny-by-default authorization per tool or operation, and never treat state handles as authentication.
- Use [[cap:entra-obo]] for downstream API calls instead of passing the caller's inbound token upstream.
- Prefer Client ID Metadata Documents (CIMD) over deprecated Dynamic Client Registration (DCR), and enforce RFC 9207 `iss` validation and credential binding in MCP clients.
- Deploy MCP servers in private subnets with no public IP addresses, and allow inbound traffic only from the gateway subnet.

## Real-world scenario

![Diagram illustrating an attacker who obtains an HR MCP server token and replays it against a Finance MCP server that skips audience validation](../images/mcp07-scenario.webp)

!!! attack "Scenario: The wrong audience"

    A company runs two MCP servers: one for HR (with access to employee data) and one for Finance (with access to accounting systems). Both use OAuth tokens from the same identity provider. An attacker obtains a valid token intended for the HR server through social engineering. They then present this token to the Finance server. Because the Finance server only checks that the token is valid, and not that it was issued specifically for Finance, the attacker gains unauthorized access to financial data using an HR credential.

    <!-- guide:seen-in-production -->

## Understanding the risk

Remote MCP deployments rely on OAuth 2.1 with Resource Indicators (RFC 8707). [Model Context Protocol (MCP) specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) restates this requirement, which became mandatory for MCP clients in MCP specification 2025-06-18. MCP servers are peers, not interchangeable resources. When an MCP server checks only a token's signature and issuer without checking the audience (`aud`) claim, an attacker can replay a valid token issued for one MCP server against another and cross trust boundaries.

Other authentication and authorization failures also expose MCP deployments:

- **Token passthrough and confused deputy.** Under [MCP specification 2026-07-28 security considerations](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations), an MCP server must accept only tokens issued for itself and must not pass the client's inbound token to upstream APIs. Forwarding caller tokens bypasses downstream audience checks and lets a caller exercise permissions held by the server. A proxy server with a static client ID must also obtain user consent per dynamically registered client to prevent confused-deputy abuse.
- **OAuth mix-up and unbound credentials.** Proof Key for Code Exchange (PKCE) and RFC 8707 resource indicators do not stop authorization server mix-up attacks. Without RFC 9207 `iss` validation on authorization responses and issuer-bound client credentials, an MCP client can transmit an authorization code or saved credential to the wrong authorization server.
- **DNS rebinding on Streamable HTTP.** Without `Origin` header validation, a malicious web page can send cross-origin requests to a local or internal Streamable HTTP server. MCP servers have been required to validate `Origin` since 2024-11-05 and 2025-03-26, and to return HTTP 403 Forbidden for invalid origins since 2025-11-25.

<!-- guide:diagram mcp07-attack -->

## The Azure solution

Use layered identity, gateway, and network controls so no single misconfiguration grants unauthorized access.

| Control | Service | Status | Layer |
|---|---|---|---|
| Audience and scope validation at the gateway | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Stateless 2026-07-28 MCP gateway enforcement | [[svc:ai-gateway]] | [[status:ai-gateway-mcp-2026-07-28]] | Gateway |
| Downstream token acquisition without passthrough | [[svc:entra-id]] | [[status:entra-obo]] | Identity |
| Client ID Metadata Documents registration | [[svc:entra-id]] | [[status:entra-cimd]] | Identity |
| Agent identities and agent identity blueprints | [[svc:entra-agent-id]] | [[status:entra-agent-id-platform]] | Identity |
| Conditional Access for agent identities and blueprints | [[svc:entra-agent-id]] | [[status:entra-ca-agent-identities]] | Identity |
| Conditional Access Agent risk condition | [[svc:entra-agent-id]] | [[status:entra-ca-agent-risk]] | Identity |
| Built-in MCP authorization and Protected Resource Metadata | [[svc:app-service]] | [[status:app-service-mcp-auth-prm]] | Hosting |
| Built-in MCP authorization and Protected Resource Metadata | [[svc:functions]] | [[status:functions-mcp-auth-prm]] | Hosting |

<!-- guide:diagram mcp07-solution -->

### Strong identity boundaries and per-request authorization

Each MCP server must have its own Microsoft Entra ID app registration with a unique Application ID URI. Clients must explicitly request tokens with the RFC 8707 `resource` parameter for the specific MCP server they intend to call.

Validate the token `aud` claim in both [[svc:apim]] and your MCP server code. If a gateway policy fails or a caller bypasses the gateway, the server still rejects tokens issued for another resource. Enforce authorization per request and per tool using role-based or attribute-based access control with a deny-by-default policy, rather than authenticating once at the server boundary or trusting an opaque state handle.

Publish Protected Resource Metadata (PRM) at `/.well-known/oauth-protected-resource` (RFC 9728) to advertise required audiences and scopes so clients request correctly scoped tokens. Apply these baseline defaults from the OWASP MCP Top 10, 2025 edition:

- Disable anonymous access and remove public test servers.
- Issue short-lived, least-privilege tokens bound to the calling identity, and store unavoidable secrets in [[cap:key-vault-rbac]].
- Use separate credentials per environment so development tokens cannot reach production MCP servers.
- Use mutual TLS between clients, gateways, and backend MCP servers where supported, and route high-privilege workflows through human approval.

### Client registration

[Client ID Metadata Documents (CIMD)](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration) became the recommended client registration method in MCP specification 2025-11-25 under Specification Enhancement Proposal (SEP) SEP-991. MCP specification 2026-07-28 deprecates Dynamic Client Registration (DCR), with earliest removal in the first revision released on or after 2027-07-28.

Microsoft Entra ID supports [[cap:entra-cimd]] ([Entra ID CIMD documentation](https://learn.microsoft.com/en-us/entra/agent-id/client-id-metadata-documents)), with no service-level agreement and not for production use. To configure it, publish PRM with `authorization_servers` set to `https://login.microsoftonline.com/{tenant}/oauth21/2026-08` (or `organizations`). The standard `/v2.0` endpoint does not select CIMD. The MCP client hosts a JSON metadata document at an HTTPS URL with `client_id` equal to that URL and `token_endpoint_auth_method` set to `none`. Before sending a CIMD client ID, the client checks `client_id_metadata_document_supported`, then completes the authorization code flow with PKCE `S256`. Client secrets and `private_key_jwt` are not supported.

Entra ID does not provide a tenant-managed domain allowlist or blocklist for CIMD URLs. Control which clients can connect through [Entra ID consent policies and admin-added clients](https://learn.microsoft.com/en-us/entra/agent-id/manage-client-id-metadata-document-clients). For a strict posture, block user consent to unverified apps and add each approved CIMD client by URL in the Microsoft Entra admin center (**Entra ID** > **Agents** > **Agent identities** > **Add agent identity**) or with `POST /beta/servicePrincipals/microsoft.graph.agentIdentity` using `clientIdMetadataDocumentUrl`. Under the default consent posture, users can grant only `openid` and `User.Read`.

Because CIMD uses a user-present delegated flow with no client credentials, [Conditional Access for agents](https://learn.microsoft.com/en-us/entra/identity/conditional-access/agent-id) evaluates the signed-in user's policies. A Conditional Access policy targeting an agent identity does not cover requests made on behalf of a user. CIMD identities still appear in agent inventory, audit logs, and sign-in logs, while app management policies do not cover CIMD metadata.

### OAuth 2.1 client and authorization server checklist

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 deprecates DCR and adds RFC 9207 `iss` validation (SEP-2468), authorization server credential binding (SEP-2352), legacy DCR `application_type` (SEP-837), and refresh token guidance (SEP-2207). See [What's new](../whats-new.md) for the full release history.

Apply these OAuth 2.1 requirements across your MCP clients and authorization servers:

- **RFC 9207 `iss` validation (2026-07-28, SEP-2468).** Clients must record the authorization server `issuer` from validated metadata before redirecting. Before sending an authorization code to a token endpoint, apply RFC 9207 Section 2.4 using plain string comparison with no normalization. If metadata advertises `authorization_response_iss_parameter_supported: true` and `iss` is present, compare `iss` to the recorded issuer and reject on mismatch. If advertised and `iss` is absent, reject. If not advertised and `iss` is present, compare and reject on mismatch. If not advertised and `iss` is absent, proceed. [[cap:entra-rfc9207-iss]] is not documented on Microsoft Learn. Live `/oauth21/2026-08` discovery documents advertised `authorization_response_iss_parameter_supported: true` on tenant, `organizations`, and `consumers` endpoints on 2026-11-26, while `common` returned inconsistent values.
- **Credential binding (2026-07-28, SEP-2352).** Clients must bind pre-registered credentials and credentials saved from DCR to the issuing authorization server's `issuer` identifier and re-register if the issuer changes. CIMD client IDs are portable and do not require re-registration.
- **Legacy DCR `application_type` (2026-07-28, SEP-837).** Clients using legacy DCR must set `application_type`, using `"native"` for native applications and `"web"` for remote web applications.
- **PKCE with `S256` (2025-06-18, clarified 2025-11-25).** Clients must implement PKCE, verify that `code_challenge_methods_supported` is present in authorization server metadata (refusing to proceed if absent), and use `S256` when technically capable.
- **Step-up consent via `WWW-Authenticate` (2025-11-25, SEP-835).** Clients must treat scopes returned in `WWW-Authenticate` challenges as authoritative for the current operation and send the union with earlier scopes on step-up.
- **Refresh token rotation (2025-06-18, updated by SEP-2207 in 2026-07-28).** Rotating refresh tokens for public clients is the authorization server's duty, not the MCP client's or server's. Clients must not assume refresh tokens are issued, and MCP servers should not include `offline_access` in `WWW-Authenticate` challenges or `scopes_supported`.

### Downstream API calls without token passthrough

MCP specification 2025-06-18 introduced the ban on token passthrough, and 2026-07-28 keeps it unchanged. An MCP server must not forward the client's access token to an upstream API. Instead, the MCP server acts as an OAuth client and acquires a separate token scoped to the downstream API.

On Azure, use [[cap:entra-obo]] (`grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer` with `requested_token_use=on_behalf_of`) for delegated downstream calls. Validate that the incoming token's `aud` claim matches your MCP server before calling Entra ID, and relay Conditional Access claims challenges (`401` with `WWW-Authenticate`) back to the client. [[cap:entra-rfc8693-token-exchange]] is not documented on Microsoft Learn for Entra ID, so use Entra On-Behalf-Of instead.

### Microsoft Entra Agent ID and Conditional Access

[[cap:entra-agent-id-platform]] reached general availability in April 2026 for all Entra tenants. [Agent identities](https://learn.microsoft.com/en-us/entra/agent-id/agent-service-principals) are single-tenant service principals with an `agent` subtype, designed to replace traditional service principals for AI agents. [Agent identity blueprints](https://learn.microsoft.com/en-us/entra/agent-id/agent-blueprint) hold shared credentials and settings for one or more agent identities, and a Conditional Access policy targeting a blueprint applies to every identity created from it. Never use blueprint client secrets in production. Configure a managed identity federated credential instead.

For public-client agents that sign in locally, [[cap:entra-agent-blueprint-modes]] and [[cap:entra-local-agent-signin]] require immutable single-instance mode (`isSingleInstance` set through Microsoft Graph beta).

Configure [[cap:entra-ca-agent-identities]] using the consolidated [Secure autonomous agents with Conditional Access](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-autonomous-agents) guidance to allowlist approved agents and block high-risk agents. Blocking high-risk agents depends on [[cap:entra-ca-agent-risk]]. Extending Entra security features to agents requires Microsoft Agent 365 (generally available for Commercial tenants on 2026-05-01, included in Microsoft 365 E7 or as an add-on to E5, A5, and Business Premium). Conditional Access for agent identities requires Microsoft 365 E7, or Agent 365 plus Entra ID P1 or E3. The Agent risk condition requires Entra ID P2 or Microsoft 365 E5. Conditional Access policies targeting an agent identity cover autonomous agent requests only. Delegated requests on behalf of a user are governed by the signed-in user's Conditional Access policies.

### Network security

Even with a valid token, network isolation limits who can reach your MCP server:

- Deploy MCP servers in private subnets of an [[svc:virtual-network]] with no public IP addresses.
- Expose MCP servers only through [[svc:apim]] or [[svc:ai-gateway]].
- Configure network security group rules to allow inbound traffic only from the gateway subnet.
- Validate the HTTP `Origin` header on every Streamable HTTP request and return HTTP 403 Forbidden for untrusted origins.

Stolen tokens cannot reach the MCP server directly from the internet. Identity enforcement and network isolation work together as separate layers.

## Implement

Validate the token signature, issuer, audience, and required scopes at the gateway, then repeat audience, scope, and `Origin` checks inside your MCP server code.

=== "API Management policy"

    Attach this `<inbound>` policy to your MCP API in Azure API Management. It uses [`validate-azure-ad-token`](https://learn.microsoft.com/en-us/azure/api-management/validate-azure-ad-token-policy) to reject tokens issued for another audience or missing the required scope. Test the `scp` claim check with a real token from your tenant before deploying.

    ```xml
    <policies>
        <inbound>
            <base />
            <validate-azure-ad-token
                tenant-id="{{tenant-id}}"
                header-name="Authorization"
                failed-validation-httpcode="401"
                failed-validation-error-message="Unauthorized. Access token is missing or invalid."
                output-token-variable-name="jwt">
                <client-application-ids>
                    <application-id>{{client-app-id}}</application-id>
                </client-application-ids>
                <audiences>
                    <audience>{{mcp-audience}}</audience>
                </audiences>
                <required-claims>
                    <claim name="scp" match="any" separator=" ">
                        <value>mcp.tools.read</value>
                    </claim>
                </required-claims>
            </validate-azure-ad-token>
        </inbound>
        <backend>
            <base />
        </backend>
        <outbound>
            <base />
        </outbound>
        <on-error>
            <base />
        </on-error>
    </policies>
    ```

=== "Python"

    Enforce `Origin` validation, audience validation, and deny-by-default per-tool scope checks inside your MCP server so a gateway bypass cannot grant access. Replace the placeholder tenant ID and audience with your server's values.

    ```python
    from collections.abc import Mapping
    import jwt

    ALLOWED_ORIGINS = {"https://portal.contoso.com"}
    EXPECTED_AUDIENCE = "api://finance-mcp-server"
    EXPECTED_ISSUER = "https://login.microsoftonline.com/00000000-0000-0000-0000-000000000000/v2.0"
    TOOL_REQUIRED_SCOPES = {
        "get_invoice": "mcp.finance.read",
        "approve_payment": "mcp.finance.write",
    }


    def authorize_tool_request(
        headers: Mapping[str, str],
        tool_name: str,
        signing_key: str,
    ) -> dict:
        origin = headers.get("Origin")
        if origin is not None and origin not in ALLOWED_ORIGINS:
            raise PermissionError("HTTP 403: Origin header is not allowed.")

        auth_header = headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise PermissionError("HTTP 401: Missing bearer token.")

        token = auth_header.removeprefix("Bearer ").strip()
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=["RS256"],
            audience=EXPECTED_AUDIENCE,
            issuer=EXPECTED_ISSUER,
            options={"require": ["exp", "aud", "iss", "sub"]},
        )

        required_scope = TOOL_REQUIRED_SCOPES.get(tool_name)
        if required_scope is None:
            raise PermissionError("HTTP 403: Tool is not authorized (deny by default).")

        token_scopes = set(str(claims.get("scp", "")).split())
        if required_scope not in token_scopes:
            raise PermissionError(f"HTTP 403: Missing required scope {required_scope}.")

        return claims
    ```

## Detect and respond

Forward [[svc:apim]] diagnostic logs and Entra ID sign-in logs to [[svc:log-analytics]] and [[svc:sentinel]] so you can alert on audience mismatches, token replay, and unauthorized tool attempts.

Run this query against `ApiManagementGatewayLogs` to find callers triggering repeated HTTP 401 or 403 authorization failures on MCP routes:

```kusto
// Requires API Management GatewayLogs enabled in Diagnostic settings.
ApiManagementGatewayLogs
| where TimeGenerated > ago(24h)
| where Url has "/mcp"
| where ResponseCode in (401, 403)
| summarize
    FailureCount = count(),
    DistinctCallers = dcount(CallerIpAddress),
    SampleErrors = make_set(LastErrorMessage, 5)
    by ApiId, ResponseCode, CallerIpAddress
| where FailureCount >= 5
| order by FailureCount desc
```

Run this query against `SigninLogs` to monitor failed token requests or Conditional Access blocks targeting your MCP server app registrations:

```kusto
// Replace the placeholder AppId with your MCP server's Entra ID application ID.
SigninLogs
| where TimeGenerated > ago(24h)
| where ResourceIdentity == "00000000-0000-0000-0000-000000000000"
| where ResultType != "0"
| summarize
    FailedSignIns = count(),
    ErrorCodes = make_set(ResultType, 10)
    by AppDisplayName, UserPrincipalName, ConditionalAccessStatus, IPAddress
| order by FailedSignIns desc
```

When an alert fires or you suspect token replay:

1. Revoke the affected user's refresh tokens or disable the compromised agent identity in Microsoft Entra ID.
2. Rotate any client credentials or federated credential trust configurations linked to the affected MCP client or server.
3. Audit recent tool invocations and downstream API calls made by the compromised principal in [[svc:log-analytics]] and [[svc:defender-xdr]] to scope data exposure.
4. Confirm that both the gateway policy and the MCP server code enforce `aud` validation, per-tool scopes, and `Origin` allowlists before restoring access.

## Review checklist

Use these checks from the [MCP implementation security review skill](../tools/security-review-skill.md) before deploying an MCP server or client:

- [ ] **MCP-01.** Authenticate every inbound MCP route with a trusted identity provider, validate a server-specific `aud` claim in both the gateway and server code, return HTTP 403 on invalid `Origin` headers, and never pass inbound tokens to upstream APIs.
- [ ] **MCP-02.** Verify opaque state handles (or legacy `Mcp-Session-Id` values) never substitute for per-request authentication and are bound to the verified caller principal.
- [ ] **MCP-06.** Verify 2026-07-28 Streamable HTTP servers reject mismatches between `Mcp-Method`, `Mcp-Name`, `MCP-Protocol-Version`, and the JSON-RPC body with HTTP 400 and error `-32020`.
- [ ] **MCP-08.** Verify MCP client OAuth callbacks enforce all four conditional branches of RFC 9207 `iss` validation, bind pre-registered and DCR credentials to the issuing authorization server's `issuer`, require PKCE `S256`, and reject dangerous authorization URL schemes.
- [ ] **MCP-10.** Verify servers implementing the Tasks extension authenticate and authorize every `tasks/get`, `tasks/update`, and `tasks/cancel` request against the task owner.
- [ ] **MCP07:2025.** Verify deny-by-default per-tool authorization, no anonymous access or public test endpoints, per-environment credentials, and private subnet isolation behind the gateway.

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->