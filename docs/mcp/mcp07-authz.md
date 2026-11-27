---
risk: MCP07
---

# MCP07: Insufficient Authentication and Authorization {#mcp07-insufficient-authentication-authorization}

## Key takeaways

- Create a separate Microsoft Entra ID app registration with a unique Application ID URI for each MCP server.
- Validate `aud` and required scopes on every request in [[svc:apim]] and your MCP server.
- Enforce deny-by-default authorization per tool or operation. Never use opaque state handles as authentication.
- Use [[cap:entra-obo]] for downstream APIs, not token passthrough.
- Use Client ID Metadata Documents (CIMD) instead of deprecated Dynamic Client Registration (DCR) where your authorization server supports it, such as [[cap:entra-cimd]]. Enforce RFC 9207 `iss` validation and credential binding in MCP clients.
- Deploy MCP servers in private subnets without public IP addresses. Limit inbound traffic to the gateway subnet when your gateway supports virtual network injection or integration.

## Real-world scenario

![Cartoon of HR staff taking financial data past a guard who skips the audience check, an example of cross-server token replay](../images/mcp07-scenario.webp)

!!! attack "Scenario: The wrong audience"

    A company runs two MCP servers, one for HR employee data and one for Finance accounting systems. Both MCP servers accept OAuth tokens from the same identity provider.

    An attacker obtains a valid token for the HR MCP server through social engineering and presents it to the Finance MCP server. The Finance MCP server checks the signature and issuer, not the audience. It accepts the HR token and returns financial data.

    <!-- guide:seen-in-production -->

## Understanding the risk

Remote MCP servers use OAuth 2.1 with Resource Indicators (RFC 8707). [Model Context Protocol (MCP) specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) keeps this rule, mandatory for MCP clients since MCP specification 2025-06-18. MCP servers are peers, not interchangeable resources. If an MCP server checks only the signature and issuer, it skips audience (`aud`) claim validation and lets attackers replay tokens across trust boundaries.

Other flaws expose MCP deployments:

- **Token passthrough and confused deputy.** Under [MCP specification 2026-07-28 security considerations](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations), an MCP server must accept only tokens issued for itself and never pass them to upstream APIs. An MCP proxy server with a static client ID must get user consent per dynamically registered client to stop confused-deputy abuse.
- **OAuth mix-up and unbound credentials.** Proof Key for Code Exchange (PKCE) and RFC 8707 do not stop mix-up attacks. Without RFC 9207 `iss` checks on authorization responses and issuer-bound credentials, MCP clients can send an authorization code or saved credential to the wrong authorization server.
- **DNS rebinding on Streamable HTTP.** Without `Origin` checks, a malicious web page can call a local or internal Streamable HTTP MCP server. MCP required `Origin` checks from 2024-11-05 for HTTP plus Server-Sent Events and 2025-03-26 for Streamable HTTP, and HTTP 403 Forbidden for invalid origins since 2025-11-25.

<!-- guide:diagram mcp07-attack -->

## The Azure solution

Layer identity, gateway, and network controls so one misconfiguration cannot grant unauthorized access.

| Control | Service | Status | Layer |
|---|---|---|---|
| Audience and scope validation at the gateway | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Stateless 2026-07-28 MCP enforcement | [[svc:ai-gateway]] | [[status:ai-gateway-mcp-2026-07-28]] | Gateway |
| Downstream tokens without passthrough | [[svc:entra-id]] | [[status:entra-obo]] | Identity |
| Client ID Metadata Documents | [[svc:entra-id]] | [[status:entra-cimd]] | Identity |
| Agent identities and blueprints | [[svc:entra-agent-id]] | [[status:entra-agent-id-platform]] | Identity |
| Conditional Access for agent identities and blueprints | [[svc:entra-agent-id]] | [[status:entra-ca-agent-identities]] | Identity |
| Conditional Access Agent risk condition | [[svc:entra-agent-id]] | [[status:entra-ca-agent-risk]] | Identity |
| Built-in MCP authorization and Protected Resource Metadata | [[svc:app-service]] | [[status:app-service-mcp-auth-prm]] | Hosting |
| Built-in MCP authorization and Protected Resource Metadata | [[svc:functions]] | [[status:functions-mcp-auth-prm]] | Hosting |

<!-- guide:diagram mcp07-solution -->

### Strong identity boundaries and per-request authorization

Give each MCP server its own Microsoft Entra ID app registration with a unique Application ID URI. MCP clients must request tokens with the RFC 8707 `resource` parameter for the specific MCP server they call.

On [[cap:entra-cimd]] (`/oauth21/2026-08`), clients send the MCP server's canonical URL as `resource` (`https://mcp.contoso.com/mcp`) and a fully qualified delegated `scope` (`https://mcp.contoso.com/mcp/mcp.finance.read`). Set the Application ID URI to that exact URL, with a non-empty path and no trailing slash.

In v2.0 tokens, validate the MCP server app's Application (client) ID GUID in `aud`, not the URL. On `/oauth2/v2.0`, Microsoft Learn documents only `scope` (`api://<app-id>/.default`), not `resource`.

Validate `aud` in [[svc:apim]] and your MCP server. The MCP server still rejects wrong-audience tokens after a gateway failure or bypass. Enforce deny-by-default role-based or attribute-based access control on every request and tool. Never authenticate only once or treat a state handle as identity.

[[svc:ai-gateway]] rejects 2026-07-28 requests without `MCP-Protocol-Version`, `Mcp-Method`, `params._meta`, or a required `Mcp-Name` header (HTTP 400, `-32602`). Send `Mcp-Name` on `tools/call`, `resources/read`, and `prompts/get`, and on `tasks/*` when you enable the Tasks extension. AI Gateway enforces per-server tool allowlists and blocklists. Microsoft Learn documents the Entra ID policy below for API Management.

Publish Protected Resource Metadata (PRM) at `/.well-known/oauth-protected-resource` (RFC 9728) to advertise required audiences and scopes. Clients then request scoped tokens.

[[cap:app-service-mcp-auth-prm]] and [[cap:functions-mcp-auth-prm]] serve PRM. [[cap:container-apps-easyauth-prm]] is an open gap.

Apply these OWASP MCP Top 10, 2025 edition defaults:

- Disable anonymous access and remove public test servers.
- Issue short-lived, least-privilege tokens bound to the calling identity. Store unavoidable secrets in [[cap:key-vault-rbac]].
- Separate credentials per environment so development tokens cannot reach production.
- Use mutual TLS across MCP clients, gateways, and MCP servers where supported. Require human approval for high-privilege workflows.

### Client registration

[Client ID Metadata Documents (CIMD)](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration) became recommended in MCP specification 2025-11-25 under SEP-991, a Specification Enhancement Proposal. MCP specification 2026-07-28 deprecates Dynamic Client Registration (DCR), with earliest removal in the first revision on or after 2027-07-28.

[[cap:entra-cimd]] registers clients by URL. Set PRM `authorization_servers` to `https://login.microsoftonline.com/{tenant}/oauth21/2026-08` or `https://login.microsoftonline.com/organizations/oauth21/2026-08`, not `/v2.0`. Check the [Entra ID CIMD documentation](https://learn.microsoft.com/en-us/entra/agent-id/client-id-metadata-documents) for the current `2026-08` version label.

The MCP client hosts JSON metadata at an HTTPS URL, with `client_id` set to that URL and `token_endpoint_auth_method` set to `none`. Before the client sends a CIMD client ID, it checks `client_id_metadata_document_supported` and runs the authorization code flow with PKCE `S256`. This preview does not support client secrets or `private_key_jwt`.

Entra ID has no tenant allowlist or blocklist for CIMD domains. Control clients with [Entra ID consent policies and admin-added clients](https://learn.microsoft.com/en-us/entra/agent-id/manage-client-id-metadata-document-clients). By default, users grant only `openid` and `User.Read`. For a strict posture, block user consent to unverified apps and add approved CIMD URLs. Add them in **Entra ID** > **Agents** > **Agent identities** > **Add agent identity**, or via `POST /beta/servicePrincipals/microsoft.graph.agentIdentity` with `clientIdMetadataDocumentUrl`.

CIMD uses a user-present delegated flow without client credentials, so Conditional Access evaluates the signed-in user's policies. See [Conditional Access for agents](https://learn.microsoft.com/en-us/entra/identity/conditional-access/agent-id). Policies that target an agent identity do not cover delegated user requests. CIMD identities appear in agent inventory, audit, and sign-in logs, but app management policies do not cover CIMD metadata.

### OAuth 2.1 client and authorization server checklist

!!! spec "Changed in 2026-07-28"

    MCP specification 2026-07-28 deprecates DCR and adds RFC 9207 `iss` validation (SEP-2468) and credential binding (SEP-2352). It also adds legacy DCR `application_type` (SEP-837) and refresh token guidance (SEP-2207). See [What's new](../whats-new.md).

Enforce these OAuth 2.1 rules on MCP clients and authorization servers:

- **RFC 9207 `iss` validation (2026-07-28, SEP-2468).** Authorization servers should return `iss` on authorization responses and errors and must advertise `authorization_response_iss_parameter_supported: true` when they do. MCP clients must record `issuer` from validated metadata before redirect. Before a client sends an authorization code to a token endpoint, apply RFC 9207 Section 2.4 exact string match without normalization:
    - If metadata advertises `true`, compare `iss` to the recorded issuer and reject an absent or mismatched value.
    - Otherwise, reject a mismatched `iss` when present, and proceed when absent.
    - For [[cap:entra-rfc9207-iss]], `/v2.0` omits that flag, so `/v2.0` clients take the second branch.
- **Credential binding (2026-07-28, SEP-2352).** MCP clients must bind pre-registered and DCR credentials to the authorization server's `issuer` and re-register if it changes. CIMD client IDs are portable and need no re-registration.
- **Legacy DCR `application_type` (2026-07-28, SEP-837).** Legacy DCR clients must set `application_type`. Native apps should set `"native"` and remote web apps should set `"web"`. Omitted values default to `"web"` under OpenID Connect.
- **PKCE `S256` (2025-06-18, clarified 2025-11-25).** MCP clients must use PKCE, verify that `code_challenge_methods_supported` appears in authorization server metadata or refuse to proceed, and use `S256` when technically capable.
- **Step-up consent (2025-11-25, SEP-835).** MCP clients must treat `WWW-Authenticate` scopes as authoritative for the current operation. On step-up, clients should request the union of earlier and new scopes. MCP servers should include `scope`.
- **Refresh token rotation (2025-06-18, SEP-2207 in 2026-07-28).** The authorization server, not MCP clients or servers, must rotate public-client refresh tokens. MCP clients must not assume the authorization server issues refresh tokens. MCP servers should omit `offline_access` from `WWW-Authenticate` and `scopes_supported`.

### Downstream API calls without token passthrough

Do not pass the caller's access token downstream. MCP specification 2025-06-18 banned token passthrough, and specification 2026-07-28 keeps that ban. Acquire a separate downstream token as an OAuth client.

Use [[cap:entra-obo]] (`grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer`, `requested_token_use=on_behalf_of`) for delegated calls. Validate the inbound `aud` claim against your MCP server before you call Entra ID. Relay Conditional Access claims challenges (HTTP 401, `WWW-Authenticate`) to the MCP client. Use On-Behalf-Of instead of [[cap:entra-rfc8693-token-exchange]].

### Microsoft Entra Agent ID and Conditional Access

Since April 2026, all Entra ID tenants can create [[cap:entra-agent-id-platform]]. [Agent identities](https://learn.microsoft.com/en-us/entra/agent-id/agent-service-principals) are single-tenant service principals with an `agent` subtype. Microsoft Learn advises against traditional service principals for AI agents.

[Agent identity blueprints](https://learn.microsoft.com/en-us/entra/agent-id/agent-blueprint) share credentials and settings across agent identities. Conditional Access policies on a blueprint cover every identity from it. Never use blueprint client secrets in production. Use a managed identity federated credential.

[[cap:entra-local-agent-signin]] requires public-client single-instance mode. Configure it under [[cap:entra-agent-blueprint-modes]]. Set `isSingleInstance` via Microsoft Graph beta. You cannot change it later.

Follow [Secure autonomous agents with Conditional Access](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-autonomous-agents) to configure [[cap:entra-ca-agent-identities]] and allowlist approved agents. Add [[cap:entra-ca-agent-risk]] to block high-risk agents.

Extended Entra agent security requires [[cap:agent-365-commercial]]. Microsoft 365 E7 includes it, and Microsoft 365 E5, A5, and Business Premium offer it as an add-on.

Conditional Access for agent identities requires Microsoft 365 E7, or Agent 365 with Entra ID P1 or Microsoft 365 E3. The Agent risk condition requires Entra ID P2 or Microsoft 365 E5. See [Identity and governance for enterprise MCP](../adoption/enterprise/identity-and-governance.md) for licenses, Enterprise-Managed Authorization, and blueprint governance.

### Network security

Even with a valid token, network isolation limits who can reach your MCP server:

- Deploy MCP servers in private subnets of a [[svc:virtual-network]] with no public IP addresses.
- Expose MCP servers only through [[svc:apim]] or [[svc:ai-gateway]].
- Restrict inbound traffic to the gateway subnet with network security group rules.
- Validate `Origin` on every Streamable HTTP request and return HTTP 403 Forbidden for untrusted origins.

The subnet rule requires virtual network injection or integration in API Management, or [[cap:ai-gateway-vnet-integration]] in AI Gateway. Even with a stolen token, attackers cannot call the MCP server from the internet. See [network security in MCP02](mcp02-privilege-escalation.md#network-security).

## Implement

Validate the token signature, issuer, audience, and scopes at the gateway. Repeat audience, scope, and `Origin` checks in your MCP server.

=== "API Management policy"

    Attach this `<inbound>` [`validate-azure-ad-token`](https://learn.microsoft.com/en-us/azure/api-management/validate-azure-ad-token-policy) policy to your MCP API to reject wrong audiences or scopes:

    1. Create the `{{tenant-id}}`, `{{client-app-id}}`, and `{{mcp-audience}}` named values in API Management.
    2. Set `{{mcp-audience}}` to the MCP server's Application (client) ID for v2.0 tokens. For v1.0 tokens, list both the client ID and the Application ID URI as `<audience>` elements, or set `requestedAccessTokenVersion` to `2`.
    3. The optional `client-application-ids` element admits only listed MCP client IDs, not the server ID. Keep it for known clients, or omit it to rely on `audiences` and `required-claims`.
    4. Test the `scp` claim check with a real tenant token before you deploy.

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

    This sample enforces `Origin`, `aud`, and deny-by-default per-tool scopes so a gateway bypass cannot grant access:

    1. Set `requestedAccessTokenVersion` to `2` for v2.0 tokens on the MCP server app and install `pyjwt[crypto]`.
    2. Replace the placeholder tenant and client IDs with your MCP server's values. Set `JWKS_URI` to the `jwks_uri` value from your tenant's `/v2.0/.well-known/openid-configuration` document.
    3. Map `jwt.InvalidTokenError` and `jwt.PyJWKClientError` to HTTP 401 so an unknown or missing `kid` never returns HTTP 500.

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

Send [[svc:apim]] diagnostic logs and Entra ID sign-in logs to [[svc:log-analytics]] with [[svc:sentinel]]. Alert on audience mismatches, token replay, and unauthorized tool calls.

Query `ApiManagementGatewayLogs` for repeated HTTP 401 or 403 MCP failures:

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

Query `SigninLogs` for failed interactive token requests and Conditional Access blocks on MCP server apps. `SigninLogs` covers interactive sign-ins only, so also query `AADNonInteractiveUserSignInLogs` for silent refreshes:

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

1. Revoke the affected user's refresh tokens or disable the compromised agent identity in Entra ID. Access tokens stay valid 60 to 90 minutes by default, so assume replay works until expiry.
2. Rotate client credentials and federated credential settings for the affected MCP client or MCP server.
3. Audit recent tool and downstream API calls by the compromised principal in [[svc:log-analytics]] and [[svc:defender-xdr]] for data exposure.
4. Confirm the gateway and MCP server enforce `aud`, per-tool scopes, and `Origin` allowlists before you restore access.

## Review checklist

Run these [MCP implementation security review skill](../tools/security-review-skill.md) checks before deployment:

- [ ] **MCP-01.** Authenticate every inbound MCP route with a trusted identity provider. Validate a server-specific `aud` claim in both the gateway and the MCP server. Return HTTP 403 on invalid `Origin` headers, and never pass inbound tokens to upstream APIs.
- [ ] **MCP-02.** Confirm opaque state handles and legacy `Mcp-Session-Id` values never replace per-request authentication. Bind them to the verified caller principal.
- [ ] **MCP-06.** Confirm 2026-07-28 Streamable HTTP MCP servers reject mismatches across `Mcp-Method`, `Mcp-Name`, `MCP-Protocol-Version`, and the JSON-RPC body with HTTP 400 and error `-32020`.
- [ ] **MCP-08.** Confirm MCP client OAuth callbacks enforce all four RFC 9207 `iss` branches and PKCE `S256`. Bind pre-registered and DCR credentials to `issuer`, and reject dangerous authorization URL schemes.
- [ ] **MCP-10.** With the Tasks extension, authenticate and authorize every `tasks/get`, `tasks/update`, and `tasks/cancel` request against the task owner.
- [ ] **MCP07:2025.** Call the MCP server directly with no token, an expired token, and another server's token. Confirm it rejects each request without the gateway.

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->