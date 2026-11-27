---
risk: MCP01
---

# MCP01: Token Mismanagement and Secret Exposure {#mcp01-token-mismanagement-secret-exposure}

## Key takeaways

- Use [[svc:managed-identities]] for Azure-to-Azure authentication instead of passwords, keys, or connection strings.
- Store unavoidable third-party credentials in [[svc:key-vault]] with Azure RBAC, runtime retrieval, scheduled rotation, and audit logging.
- Accept only tokens issued for your MCP server, and acquire separate downstream tokens with [[cap:entra-obo]] instead of token passthrough.
- Never collect passwords, API keys, or tokens through form-mode elicitation. Use URL-mode elicitation instead.
- Keep credentials out of model context, logs, and opaque state handles, and set short expirations on [[svc:managed-redis]] state.
- Restrict Key Vault to private traffic over a [[svc:virtual-network]] with a [[svc:private-link]].

## Real-world scenario

![Diagram showing a developer committing hardcoded secret keys to a public GitHub repository where an attacker retrieves them](../images/mcp01-scenario.webp)

!!! attack "Scenario: The accidental GitHub leak"

    Nelson is a developer building an MCP server that connects to his company's customer database. To test his setup, he hardcodes the database password in his code:

    `connection_string = 'Server=prod;Password=SuperSecret123'`

    He commits the code to GitHub. Within hours, automated bots scanning public repositories find the credential. By morning, attackers have downloaded the entire customer database with names, emails, and purchase history, and demand ransom.

    <!-- guide:seen-in-production -->

## Understanding the risk

MCP servers require credentials to access databases, APIs, and downstream services. When you store secrets in source code, plain-text configuration files, build-time environment variables, or unredacted logs, attackers can steal them and reach every connected backend. Because one MCP server often connects to many tools and backends with broad privileges, a single exposed credential can compromise several systems at once.

Secrets can also leak into model context, a failure called contextual secret leakage. Credentials passed in tool arguments, tool outputs, or opaque state handles can enter the model context window, conversation history, telemetry logs, or retrieval stores. An attacker or another user can then extract them with a crafted prompt.

!!! spec "Changed in 2026-07-28"

    Model Context Protocol (MCP) specification 2026-07-28 removes protocol-level sessions and the `Mcp-Session-Id` header under Specification Enhancement Proposal (SEP) entries SEP-2567 and SEP-2575. Servers that need state across requests now issue an opaque state handle instead of keeping a protocol session. See [What's new](../whats-new.md) for the full list of 2026-07-28 changes.

Three protocol rules govern secret handling in MCP specification 2026-07-28:

- **Token passthrough ban and confused deputy defense.** An MCP server must validate the audience (`aud`) claim and accept only tokens issued for itself. This rule from the [MCP authorization security considerations](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations) dates from 2025-06-18 and is unchanged in 2026-07-28. The MCP server must not pass the caller's inbound token to an upstream API. Passing a caller's token upstream or proxying requests with a static client ID without per-client consent creates a confused deputy vulnerability.
- **No secrets in form-mode elicitation.** MCP servers must not use form-mode elicitation to request passwords, API keys, access tokens, or payment credentials. Revision 2025-06-18 barred MCP servers from requesting sensitive information through elicitation. Revision 2025-11-25 added URL mode and narrowed that ban to form mode. The [MCP specification 2026-07-28 elicitation rules](https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation) keep that limit. Form inputs pass through the MCP client and can enter model context or logs. Use URL-mode elicitation for sensitive inputs, but never use URL mode to authorize the MCP client's access to the MCP server. In 2026-07-28 [Multi Round-Trip Requests (MRTR)](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr), `requestState` is attacker-controlled input. Protect its integrity with HMAC or AEAD whenever it affects authorization, resource access, or business logic.
- **No secrets in mirrored headers.** MCP servers should not annotate passwords, keys, tokens, or personal data with `x-mcp-header` because gateways and intermediaries inspect HTTP headers.

<!-- guide:diagram mcp01-attack -->

Common mistakes that expose MCP secrets include:

- Hardcoding passwords or API keys in source control or plain-text configuration files.
- Injecting secrets at build time instead of runtime.
- Logging full API responses, headers, or tool outputs that contain tokens.
- Using long-lived tokens that never expire or skipping audience validation.
- Allowing credentials to persist in model context memory, opaque state handles, or retrieval stores.

## The Azure solution

Azure separates workload identity from application code and isolates unavoidable secrets inside a private vault.

| Control | Service | Status | Layer |
|---|---|---|---|
| Passwordless Azure-to-Azure identity | [[svc:managed-identities]] | [[status:managed-identities-uami]] | Identity |
| Centralized secret storage, RBAC, and rotation | [[svc:key-vault]] | [[status:key-vault-rbac]] | Secrets |
| Downstream delegated token exchange (On-Behalf-Of) | [[svc:entra-id]] | [[status:entra-obo]] | Identity |
| Inbound token audience validation | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Document prompt-injection inspection (safety net) | [[svc:prompt-shields]] | [[status:prompt-shields-documents]] | AI safety |

For an Azure API Management `validate-azure-ad-token` policy example, see [Implement on MCP02](mcp02-privilege-escalation.md#implement).

**Prefer identity over secrets.** Assign [[cap:managed-identities-uami]] to every Azure-hosted MCP server. Azure services trust that identity, so your MCP server accesses databases, storage, and Azure Key Vault without passwords, keys, or connection strings.

**Centralize unavoidable secrets and enforce lifecycle governance.** When a tool must call a third-party API with a static credential, store it with [[cap:key-vault-rbac]]. Retrieve secrets at runtime and never inject them at build time. Rotate credentials on a schedule, and enable purge protection and Key Vault access logging. Back sensitive keys with hardware security modules where compliance requires them. Maintain a credential lifecycle policy and run periodic audits of configurations, endpoints, and stored contexts.

**Request narrowly scoped, short-lived tokens.** Request each access token for your MCP server's audience with only the scopes the tool needs. Never share a token across workloads or agents. Microsoft Entra ID access tokens last 60 to 90 minutes by default.

**Acquire separate downstream tokens with On-Behalf-Of.** Never pass the caller's inbound access token upstream. Validate that the inbound token's `aud` claim matches your MCP server, then use [[cap:entra-obo]] to exchange that token for a separate, narrowly scoped downstream token. Relay any Conditional Access claims challenge (`401` with `WWW-Authenticate`) to the caller. Because [[cap:entra-rfc8693-token-exchange]] is not documented on Microsoft Learn, use the [Microsoft Entra ID On-Behalf-Of flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-on-behalf-of-flow).

**Isolate secrets from model context and state handles.** Use ephemeral execution contexts for any operation that handles credentials. Redact tokens and keys from tool outputs and telemetry before returning results to the model or writing to logs. Under the [MCP security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices), never treat possession of a state handle as authentication. Store handle state in [[svc:managed-redis]] under `{tenantId}:{userId}:{handleId}` with a short time-to-live, such as 15 minutes. When a workflow requires user-supplied credentials, use URL-mode elicitation and verify the authenticated user who opens the link.

**Use response inspection as a safety net.** Enable [[cap:prompt-shields-documents]] to flag indirect prompt-injection attempts that target secrets in retrieved content, and apply [[cap:apim-mcp-content-safety]] at the gateway. Treat inspection and redaction as secondary safety nets, not primary controls.

<!-- guide:diagram mcp01-solution -->

### Network security

Keep Key Vault traffic private and restrict MCP server egress:

- Deploy [[svc:key-vault]] with a [[svc:private-link]] so secrets never traverse the public internet.
- Set `publicNetworkAccess` to `Disabled` on Key Vault to block public connections.
- Route MCP server traffic to Key Vault through your [[svc:virtual-network]].
- Restrict MCP server egress with [[cap:azure-firewall-fqdn]] so a server-side request forgery (SSRF) bug reaches only approved hosts. The allowlist limits which destinations a leaked managed identity or bearer token can reach, but it does not stop the leak.

## Implement

Before you deploy the Bicep template, confirm you hold the Owner or User Access Administrator role on the target resource group so Azure can create the RBAC role assignment. The template disables public network access and creates no private endpoint. Add a private endpoint as described in Network security before you write secrets.

=== "Bicep"

    ```bicep
    param location string = resourceGroup().location
    param vaultName string
    param identityName string

    resource uami 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
      name: identityName
      location: location
    }

    resource kv 'Microsoft.KeyVault/vaults@2024-11-01' = {
      name: vaultName
      location: location
      properties: {
        tenantId: subscription().tenantId
        sku: {
          family: 'A'
          name: 'standard'
        }
        enableRbacAuthorization: true
        enablePurgeProtection: true
        softDeleteRetentionInDays: 90
        publicNetworkAccess: 'Disabled'
      }
    }

    var kvSecretsUserRoleId = '4633458b-17de-408a-b874-0445c86b69e6'

    resource secretsUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
      name: guid(kv.id, uami.id, kvSecretsUserRoleId)
      scope: kv
      properties: {
        principalId: uami.properties.principalId
        principalType: 'ServicePrincipal'
        roleDefinitionId: subscriptionResourceId(
          'Microsoft.Authorization/roleDefinitions',
          kvSecretsUserRoleId
        )
      }
    }
    ```

=== "Python"

    ```python
    import os
    import re
    from azure.identity import ManagedIdentityCredential
    from azure.keyvault.secrets import SecretClient

    REDACTED_SUBSTRINGS = (
        "authorization",
        "password",
        "pass",
        "pwd",
        "token",
        "secret",
        "key",
        "credential",
        "connection",
        "cookie",
        "signature",
    )
    SECRET_VALUE_RE = re.compile(
        r"(?i)(Bearer\s+[A-Za-z0-9\-._~+/]+=*|Password\s*=|AccountKey\s*=|\bsig=)"
    )


    def get_runtime_secret(secret_name: str) -> str:
        """Retrieve a third-party secret from Key Vault using a user-assigned managed identity."""
        vault_url = os.environ["KEY_VAULT_URL"]
        client_id = os.environ["AZURE_CLIENT_ID"]
        credential = ManagedIdentityCredential(client_id=client_id)
        client = SecretClient(vault_url=vault_url, credential=credential)
        return client.get_secret(secret_name).value


    def _is_sensitive_key(key: str) -> bool:
        lowered = key.lower()
        return any(part in lowered for part in REDACTED_SUBSTRINGS)


    def redact_tool_output(value: object) -> object:
        """Recursively strip secret-bearing fields and values before returning tool results."""
        if isinstance(value, dict):
            return {
                k: ("[REDACTED]" if _is_sensitive_key(str(k)) else redact_tool_output(v))
                for k, v in value.items()
            }
        if isinstance(value, list):
            return [redact_tool_output(item) for item in value]
        if isinstance(value, str) and SECRET_VALUE_RE.search(value):
            return "[REDACTED]"
        return value
    ```

## Detect and respond

Send Key Vault `AuditEvent` diagnostics and MCP server application logs to [[svc:log-analytics]] so you can spot credential abuse and accidental token logging.

Run this Kusto query to detect spikes in Key Vault secret reads or unauthorized read attempts:

```kusto
// Add your workspace's caller object ID column (from claim http://schemas.microsoft.com/identity/claims/objectidentifier) to the summarize clause if present.
AzureDiagnostics
| where ResourceProvider == "MICROSOFT.KEYVAULT"
| where OperationName in ("SecretGet", "SecretList")
| summarize
    TotalCalls = count(),
    DeniedCalls = countif(httpStatusCode_d in (401, 403))
    by CallerIPAddress, bin(TimeGenerated, 15m)
| where DeniedCalls > 0 or TotalCalls > 50
| order by TimeGenerated desc
```

Run this Kusto query to find potential bearer tokens or connection strings in [[svc:app-insights]] traces:

```kusto
AppTraces
| where TimeGenerated > ago(24h)
| where Message matches regex @"(?i)(Bearer\s+[A-Za-z0-9\-._~+/]+=*|Password\s*=|AccountKey\s*=)"
| project TimeGenerated, AppRoleName, OperationId, SeverityLevel
| order by TimeGenerated desc
```

If you suspect a credential or token has leaked, take these steps in order:

1. Revoke and rotate the exposed secret in Key Vault or invalidate the compromised token and refresh tokens in Entra ID.
2. Delete affected state entries from Managed Redis and purge any conversation history or retrieval index entries that captured the value.
3. Review Key Vault `AuditEvent` logs and Entra ID sign-in logs for the exposure window to find which downstream APIs or records the credential accessed.
4. Replace the leaked credential path with a user-assigned managed identity or runtime Key Vault lookup before restoring traffic.

## Review checklist

Use this checklist alongside the [MCP implementation security review](../tools/security-review-skill.md) skill when reviewing an MCP server:

- [ ] Confirm no passwords, API keys, tokens, or connection strings exist in source control, configuration files, or build-time environment variables (skill `MCP01:2025` test).
- [ ] Verify the MCP server uses a dedicated application identity, validates its `aud` claim on every request, and never passes the caller's `Authorization` header upstream (`MCP-01`).
- [ ] Confirm access tokens are short-lived, narrowly scoped to the MCP server, and bound to a specific user or agent identity (skill `MCP01:2025` test).
- [ ] Verify delegated downstream calls use Microsoft Entra ID On-Behalf-Of to acquire a separate token rather than token passthrough (`MCP-01`).
- [ ] Confirm every opaque state handle uses a CSPRNG, is bound to `{tenantId}:{userId}:{handleId}`, and is never accepted as authentication (`MCP-02`).
- [ ] Verify no `x-mcp-header` schema annotation mirrors passwords, API keys, tokens, or personal data into HTTP headers (`MCP-06`).
- [ ] Confirm no `ElicitRequest` uses form mode to collect passwords, API keys, access tokens, or payment credentials (`MCP-09`).
- [ ] Verify URL-mode elicitation authenticates the user and protects `requestState` integrity with HMAC or AEAD (`MCP-09`).
- [ ] Verify your MCP server redacts secrets from tool outputs, error messages, and telemetry before logging them or returning them to the model.
- [ ] Confirm Key Vault enforces Azure RBAC, purge protection, and disabled public network access, and that each stored credential has a rotation owner and schedule.

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
