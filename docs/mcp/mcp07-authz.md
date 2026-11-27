---
risk: MCP07
---

# MCP07: Insufficient Authentication and Authorization {#mcp07-insufficient-authentication-authorization}

## Key takeaways

- Create a separate Microsoft Entra ID app registration with a unique Application ID URI for each MCP server.
- Validate the token `aud` claim and required scopes on every request in both [[svc:apim]] and your MCP server code.
- Enforce deny-by-default authorization per tool or operation, and never treat opaque state handles as authentication.
- Use [[cap:entra-obo]] to call downstream APIs instead of forwarding the caller's inbound token.
- Use Client ID Metadata Documents (CIMD) instead of deprecated Dynamic Client Registration (DCR) where your authorization server supports it, such as [[cap:entra-cimd]]. Enforce RFC 9207 `iss` validation and credential binding in MCP clients.
- Deploy MCP servers in private subnets without public IP addresses. Restrict inbound traffic to the gateway subnet when your gateway supports virtual network injection or integration.

## Real-world scenario

![Cartoon of HR staff taking financial data past a guard who skips the audience check, an example of cross-server token replay](../images/mcp07-scenario.webp)

!!! attack "Scenario: The wrong audience"

    A company runs two MCP servers, one for HR employee data and one for Finance accounting systems. Both MCP servers accept OAuth tokens from the same identity provider.

    An attacker obtains a valid token for the HR MCP server through social engineering and presents it to the Finance MCP server. The Finance MCP server checks the token signature and issuer, but not its audience. It accepts the HR token and returns financial data.

    <!-- guide:seen-in-production -->

## Understanding the risk

MCP authorization for remote MCP servers uses OAuth 2.1 with Resource Indicators (RFC 8707). [Model Context Protocol (MCP) specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) keeps this requirement, which became mandatory for MCP clients in MCP specification 2025-06-18. MCP servers are peers, not interchangeable resources. If an MCP server verifies only the token signature and issuer and skips audience (`aud`) claim validation, it accepts tokens issued for other MCP servers. An attacker can then replay a valid token from one MCP server against another across trust boundaries.

Other authentication and authorization failures also expose MCP deployments:

- **Token passthrough and confused deputy.** Under [MCP specification 2026-07-28 security considerations](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations), an MCP server must accept only tokens issued for itself. It must not pass the caller's inbound token to upstream APIs. An MCP proxy server with a static client ID must also obtain user consent for each dynamically registered client to prevent confused-deputy abuse.
- **OAuth mix-up and unbound credentials.** Proof Key for Code Exchange (PKCE) and RFC 8707 resource indicators do not stop authorization server mix-up attacks. Without RFC 9207 `iss` validation on authorization responses and issuer-bound client credentials, an MCP client can send an authorization code or saved credential to the wrong authorization server.
- **DNS rebinding on Streamable HTTP.** Without `Origin` header validation, a malicious web page can send cross-origin requests to a local or internal Streamable HTTP MCP server. The MCP specification has required `Origin` validation since 2024-11-05 for the HTTP plus Server-Sent Events transport and since 2025-03-26 for Streamable HTTP. Since 2025-11-25, MCP servers must return HTTP 403 Forbidden for invalid origins.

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

Give each MCP server its own Microsoft Entra ID app registration with a unique Application ID URI. MCP clients must request tokens with the RFC 8707 `resource` parameter for the specific MCP server they call. On the [[cap:entra-cimd]] path (`/oauth21/2026-08`), MCP clients send `resource` set to the MCP server's canonical URL, such as `https://mcp.contoso.com/mcp`. They pair it with a fully qualified delegated `scope`, such as `https://mcp.contoso.com/mcp/mcp.finance.read`. Set the MCP server app's Application ID URI to that exact URL, with a non-empty path and no trailing slash. In a v2.0 access token, `aud` holds the MCP server app's Application (client) ID GUID rather than the URL, so validate the GUID. On `/oauth2/v2.0`, Microsoft Learn documents only `scope`, such as `api://<app-id>/.default`, and does not document `resource`.

Validate the token `aud` claim in both [[svc:apim]] and your MCP server code. If a gateway policy fails or a caller bypasses the gateway, the MCP server still rejects tokens issued for another resource. Enforce deny-by-default authorization on every request and every tool with role-based or attribute-based access control. Do not authenticate once at the server boundary or treat a state handle as proof of identity. [[svc:ai-gateway]] rejects any 2026-07-28 request missing `MCP-Protocol-Version`, `Mcp-Method`, `params._meta`, or a required `Mcp-Name` header with HTTP 400 and error `-32602`. `Mcp-Name` is required on `tools/call`, `resources/read`, and `prompts/get`, and on `tasks/*` when the Tasks extension is enabled. AI Gateway also enforces per-server tool allowlists and blocklists. The Entra ID audience validation policy on this page is documented for API Management.

Publish Protected Resource Metadata (PRM) at `/.well-known/oauth-protected-resource` (RFC 9728) to advertise required audiences and scopes. MCP clients then request correctly scoped tokens. On Azure, [[cap:app-service-mcp-auth-prm]] and [[cap:functions-mcp-auth-prm]] serve PRM, while [[cap:container-apps-easyauth-prm]] is an open gap. Apply these baseline defaults from the OWASP MCP Top 10, 2025 edition:

- Disable anonymous access and remove public test servers.
- Issue short-lived, least-privilege tokens bound to the calling identity, and store unavoidable secrets in [[cap:key-vault-rbac]].
- Use separate credentials per environment so development tokens cannot reach production MCP servers.
- Use mutual TLS between MCP clients, gateways, and backend MCP servers where supported, and require human approval for high-privilege workflows.

### Client registration

[Client ID Metadata Documents (CIMD)](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration) became the recommended client registration method in MCP specification 2025-11-25 under SEP-991 (a Specification Enhancement Proposal). MCP specification 2026-07-28 deprecates Dynamic Client Registration (DCR), with earliest removal in the first revision released on or after 2027-07-28.

[[cap:entra-cimd]] lets an MCP client register by URL. Publish PRM with `authorization_servers` set to `https://login.microsoftonline.com/{tenant}/oauth21/2026-08` or `https://login.microsoftonline.com/organizations/oauth21/2026-08`. The `2026-08` segment is a version label, so check the [Entra ID CIMD documentation](https://learn.microsoft.com/en-us/entra/agent-id/client-id-metadata-documents) for the current value. The standard `/v2.0` endpoint does not select CIMD. The MCP client hosts a JSON metadata document at an HTTPS URL with `client_id` set to that URL and `token_endpoint_auth_method` set to `none`. Before sending a CIMD client ID, the MCP client checks `client_id_metadata_document_supported` and completes the authorization code flow with PKCE `S256`. This preview does not support client secrets or `private_key_jwt`.

Entra ID does not provide a tenant-managed domain allowlist or blocklist for CIMD URLs. Control which MCP clients can connect with [Entra ID consent policies and admin-added clients](https://learn.microsoft.com/en-us/entra/agent-id/manage-client-id-metadata-document-clients). For a strict posture, block user consent to unverified apps and add each approved CIMD client by URL. Add clients in the Microsoft Entra admin center (**Entra ID** > **Agents** > **Agent identities** > **Add agent identity**) or with `POST /beta/servicePrincipals/microsoft.graph.agentIdentity` and `clientIdMetadataDocumentUrl`. Under the default consent posture, users can grant only `openid` and `User.Read`.

Because CIMD uses a user-present delegated flow with no client credentials, Conditional Access evaluates the signed-in user's policies for CIMD clients, as described in [Conditional Access for agents](https://learn.microsoft.com/en-us/entra/identity/conditional-access/agent-id). A Conditional Access policy that targets an agent identity does not cover requests made on behalf of a user. CIMD identities still appear in agent inventory, audit logs, and sign-in logs, but app management policies do not cover CIMD metadata.

### OAuth 2.1 client and authorization server checklist

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 deprecates DCR and adds RFC 9207 `iss` validation (SEP-2468), authorization server credential binding (SEP-2352), legacy DCR `application_type` (SEP-837), and refresh token guidance (SEP-2207). See [What's new](../whats-new.md) for the full release history.

Apply these OAuth 2.1 requirements across your MCP clients and authorization servers:

- **RFC 9207 `iss` validation (2026-07-28, SEP-2468).** Authorization servers should include `iss` on authorization responses, including errors, and must advertise `authorization_response_iss_parameter_supported: true` when they do. Before redirecting, MCP clients must record the authorization server `issuer` from validated metadata. Before sending an authorization code to a token endpoint, apply RFC 9207 Section 2.4 with exact string comparison and no normalization. If metadata advertises `authorization_response_iss_parameter_supported: true`, compare `iss` to the recorded issuer and reject when `iss` is absent or mismatched. If metadata does not advertise it, compare `iss` and reject on mismatch when `iss` is present, or proceed when `iss` is absent. For [[cap:entra-rfc9207-iss]], the `/v2.0` discovery document omits `authorization_response_iss_parameter_supported`, so MCP clients on `/v2.0` follow the not-advertised branches.
- **Credential binding (2026-07-28, SEP-2352).** MCP clients must bind pre-registered credentials and credentials saved from DCR to the issuing authorization server's `issuer` identifier and re-register if the issuer changes. CIMD client IDs are portable and do not require re-registration.
- **Legacy DCR `application_type` (2026-07-28, SEP-837).** MCP clients using legacy DCR must set `application_type`. Native applications should set `"native"`, and remote web applications should set `"web"`. Under OpenID Connect, an omitted value defaults to `"web"`.
- **PKCE with `S256` (2025-06-18, clarified 2025-11-25).** MCP clients must implement PKCE, verify that `code_challenge_methods_supported` is present in authorization server metadata, refuse to proceed if it is absent, and use `S256` when technically capable.
- **Step-up consent via `WWW-Authenticate` (2025-11-25, SEP-835).** MCP clients must treat scopes in a `WWW-Authenticate` challenge as authoritative for the current operation. On step-up, MCP clients should request the union of the new and earlier scopes. MCP servers should include `scope` in the challenge.
- **Refresh token rotation (2025-06-18, updated by SEP-2207 in 2026-07-28).** The authorization server, not the MCP client or MCP server, must rotate refresh tokens for public clients. MCP clients must not assume refresh tokens are issued, and MCP servers should not include `offline_access` in `WWW-Authenticate` challenges or `scopes_supported`.

### Downstream API calls without token passthrough

MCP specification 2025-06-18 banned token passthrough, and MCP specification 2026-07-28 keeps that ban. An MCP server must not forward the caller's access token to a downstream API. Instead, the MCP server acts as an OAuth client and acquires a separate token scoped to that downstream API.

On Azure, use [[cap:entra-obo]] (`grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer` with `requested_token_use=on_behalf_of`) for delegated downstream calls. Before calling Entra ID, validate that the incoming token's `aud` claim matches your MCP server. Relay any Conditional Access claims challenges (HTTP 401 with `WWW-Authenticate`) back to the MCP client. On Entra ID, use On-Behalf-Of instead of [[cap:entra-rfc8693-token-exchange]].

### Microsoft Entra Agent ID and Conditional Access

Since April 2026, every Entra ID tenant can create [[cap:entra-agent-id-platform]]. [Agent identities](https://learn.microsoft.com/en-us/entra/agent-id/agent-service-principals) are single-tenant service principals with an `agent` subtype. Microsoft Learn advises against traditional service principals for AI agents. [Agent identity blueprints](https://learn.microsoft.com/en-us/entra/agent-id/agent-blueprint) hold shared credentials and settings for one or more agent identities. A Conditional Access policy that targets a blueprint applies to every identity created from it. Never use blueprint client secrets in production. Configure a managed identity federated credential instead.

For [[cap:entra-local-agent-signin]], configure public-client agents in single-instance mode, one of the [[cap:entra-agent-blueprint-modes]]. Set `isSingleInstance` through Microsoft Graph beta. You cannot change it afterward.

Follow [Secure autonomous agents with Conditional Access](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-autonomous-agents) to configure [[cap:entra-ca-agent-identities]], allowlist approved agents, and block high-risk agents. Blocking high-risk agents requires [[cap:entra-ca-agent-risk]]. Extending Microsoft Entra security features to agents requires [[cap:agent-365-commercial]], which is included with Microsoft 365 E7 or available as an add-on to Microsoft 365 E5, A5, and Business Premium. Conditional Access for agent identities requires Microsoft 365 E7, or Agent 365 with Microsoft Entra ID P1 or Microsoft 365 E3. The Agent risk condition requires Entra ID P2 or Microsoft 365 E5. For licensing, Enterprise-Managed Authorization, and blueprint governance, read [Identity and governance for enterprise MCP](../adoption/enterprise/identity-and-governance.md).

### Network security

Even with a valid token, network isolation limits who can reach your MCP server:

- Deploy MCP servers in private subnets of a [[svc:virtual-network]] with no public IP addresses.
- Expose MCP servers only through [[svc:apim]] or [[svc:ai-gateway]].
- Configure network security group rules to allow inbound traffic only from the gateway subnet.
- Validate the HTTP `Origin` header on every Streamable HTTP request and return HTTP 403 Forbidden for untrusted origins.

API Management requires virtual network injection or integration, and AI Gateway requires [[cap:ai-gateway-vnet-integration]], before that subnet rule applies. See [network security in MCP02](mcp02-privilege-escalation.md#network-security). An attacker who steals a token still cannot call the MCP server from the internet.

## Implement

Validate the token signature, issuer, audience, and required scopes at the gateway, then repeat audience, scope, and `Origin` checks inside your MCP server code.

=== "API Management policy"

    First create the `{{tenant-id}}`, `{{client-app-id}}`, and `{{mcp-audience}}` named values in Azure API Management. For v2.0 tokens, set `{{mcp-audience}}` to your MCP server's Application (client) ID. For v1.0 tokens, list both the client ID and the Application ID URI as `<audience>` elements, or set `requestedAccessTokenVersion` to `2` as in the Python tab. The optional `client-application-ids` element admits only the listed MCP client application IDs, not the MCP server's own ID. Keep it when your MCP clients are known, or omit it and rely on `audiences` and `required-claims`. Attach this `<inbound>` policy to your MCP API in API Management. The [`validate-azure-ad-token`](https://learn.microsoft.com/en-us/azure/api-management/validate-azure-ad-token-policy) policy rejects tokens issued for another audience or missing a required scope. Before deploying, test the `scp` claim check with a real token from your tenant.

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
                        <value>mcp.finance.read</value>
                        <value>mcp.finance.write</value>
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

    Configure your MCP server app registration to issue v2.0 tokens (`requestedAccessTokenVersion` set to `2`) and install `pyjwt[crypto]`. Set `JWKS_URI` to the `jwks_uri` value from your tenant's `/v2.0/.well-known/openid-configuration` document. In your request handler, map both `jwt.InvalidTokenError` and `jwt.PyJWKClientError` to HTTP 401 so tokens with an unknown or missing `kid` do not return HTTP 500. Replace the placeholder tenant ID and client ID with your MCP server's values. This sample enforces `Origin` validation, audience validation, and deny-by-default per-tool scope checks inside your MCP server so a gateway bypass cannot grant access.

    ```python
    from collections.abc import Mapping
    import jwt

    ALLOWED_ORIGINS = {"https://portal.contoso.com"}
    TENANT_ID = "00000000-0000-0000-0000-000000000000"
    EXPECTED_AUDIENCE = "11111111-1111-1111-1111-111111111111"  # Application (client) ID of the MCP server app; v2.0 tokens carry it in aud
    EXPECTED_ISSUER = f"https://login.microsoftonline.com/{TENANT_ID}/v2.0"
    JWKS_URI = f"https://login.microsoftonline.com/{TENANT_ID}/discovery/v2.0/keys"
    jwks_client = jwt.PyJWKClient(JWKS_URI)
    TOOL_REQUIRED_SCOPES = {
        "get_invoice": "mcp.finance.read",
        "approve_payment": "mcp.finance.write",
    }


    def authorize_tool_request(
        headers: Mapping[str, str],
        tool_name: str,
    ) -> dict:
        normalized_headers = {key.lower(): value for key, value in headers.items()}
        origin = normalized_headers.get("origin")
        if origin is not None and origin not in ALLOWED_ORIGINS:
            raise PermissionError("HTTP 403: Origin header is not allowed.")

        auth_header = normalized_headers.get("authorization", "")
        if not auth_header.startswith("Bearer "):
            raise PermissionError("HTTP 401: Missing bearer token.")

        token = auth_header.removeprefix("Bearer ").strip()
        signing_key = jwks_client.get_signing_key_from_jwt(token).key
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

Send [[svc:apim]] diagnostic logs and Entra ID sign-in logs to a [[svc:log-analytics]] workspace with [[svc:sentinel]] enabled so you can alert on audience mismatches, token replay, and unauthorized tool attempts.

Run this query against `ApiManagementGatewayLogs` to find MCP APIs that return repeated HTTP 401 or 403 authorization failures:

```kusto
// Requires API Management GatewayLogs enabled in Diagnostic settings.
ApiManagementGatewayLogs
| where TimeGenerated > ago(24h)
| where Url has "/mcp"
| where ResponseCode in (401, 403)
| summarize
    FailureCount = count(),
    DistinctCallers = dcount(CallerIpAddress),
    ErrorReasons = make_set(LastErrorReason, 5),
    SampleErrors = make_set(LastErrorMessage, 5)
    by ApiId, ResponseCode
| where FailureCount >= 5
| order by FailureCount desc
```

Run this query against `SigninLogs` to monitor failed interactive token requests and Conditional Access blocks for your MCP server app registrations. Because `SigninLogs` covers only interactive sign-ins, also query `AADNonInteractiveUserSignInLogs` for silent token refreshes:

```kusto
// Replace the ResourceIdentity placeholder with your MCP server app's application (client) ID.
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

1. Revoke the affected user's refresh tokens or disable the compromised agent identity in Entra ID. Issued access tokens remain valid until they expire, 60 to 90 minutes by default, so assume a replayed token still works at your MCP server until expiration.
2. Rotate client credentials and federated credential trust configurations for the affected MCP client or MCP server.
3. Audit recent tool calls and downstream API calls by the compromised principal in [[svc:log-analytics]] and [[svc:defender-xdr]] to determine data exposure.
4. Before restoring access, confirm that both the gateway policy and the MCP server code enforce `aud` validation, per-tool scopes, and `Origin` allowlists.

## Review checklist

Use these checks from the [MCP implementation security review skill](../tools/security-review-skill.md) before you deploy an MCP server or MCP client:

- [ ] **MCP-01.** Authenticate every inbound MCP route with a trusted identity provider, validate a server-specific `aud` claim in both the gateway and MCP server code, return HTTP 403 on invalid `Origin` headers, and never pass inbound tokens to upstream APIs.
- [ ] **MCP-02.** Verify that opaque state handles and legacy `Mcp-Session-Id` values never substitute for per-request authentication and are bound to the verified caller principal.
- [ ] **MCP-06.** Verify that 2026-07-28 Streamable HTTP MCP servers reject mismatches between `Mcp-Method`, `Mcp-Name`, `MCP-Protocol-Version`, and the JSON-RPC body with HTTP 400 and error `-32020`.
- [ ] **MCP-08.** Verify that MCP client OAuth callbacks enforce all four conditional branches of RFC 9207 `iss` validation, bind pre-registered and DCR credentials to the issuing authorization server's `issuer`, require PKCE `S256`, and reject dangerous authorization URL schemes.
- [ ] **MCP-10.** Verify that MCP servers implementing the Tasks extension authenticate and authorize every `tasks/get`, `tasks/update`, and `tasks/cancel` request against the task owner.
- [ ] **MCP07:2025.** Send requests with no token, an expired token, and a token issued for another MCP server directly to the MCP server, and confirm that it rejects each one without relying on the gateway.

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->