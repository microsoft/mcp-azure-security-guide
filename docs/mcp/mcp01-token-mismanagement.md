---
risk: MCP01
---

# MCP01: Token Mismanagement and Secret Exposure {#mcp01-token-mismanagement-secret-exposure}

## Key takeaways

- Use [[svc:managed-identities]] for Azure-to-Azure access instead of static credentials.
- Store unavoidable third-party secrets in [[svc:key-vault]] with Azure RBAC, runtime lookup, scheduled rotation, and audit logging.
- Accept only tokens issued for your MCP server and block token passthrough. Acquire separate downstream tokens with [[cap:entra-obo]].
- Collect secrets with URL-mode elicitation, never form mode.
- Strip secrets from model context, logs, and handles. Set short expirations in [[svc:managed-redis]].
- Restrict Key Vault to a [[svc:virtual-network]] with a [[svc:private-link]].

## Real-world scenario

![Diagram showing a developer committing hardcoded secret keys to a public GitHub repository where an attacker retrieves them](../images/mcp01-scenario.webp)

!!! attack "Scenario: The accidental GitHub leak"

    Nelson is a developer building an MCP server that connects to his company's customer database. To test his setup, he hardcodes the database password in his code:

    `connection_string = 'Server=prod;Password=SuperSecret123'`

    He commits the code to GitHub. Within hours, automated bots scanning public repositories find the credential. By morning, attackers have downloaded the entire customer database with names, emails, and purchase history, and demand ransom.

    <!-- guide:seen-in-production -->

## Understanding the risk

MCP servers require credentials to access databases, APIs, and downstream services. Because one MCP server often connects to many tools with broad privileges, one exposed credential can compromise several backends.

Tool arguments, tool outputs, or opaque state handles can leak secrets into model context, conversation history, telemetry logs, or retrieval stores. That failure, called contextual secret leakage, lets attackers or other users extract those secrets with a crafted prompt.

!!! spec "Changed in 2026-07-28"

    Model Context Protocol (MCP) specification 2026-07-28 removes protocol-level sessions and `Mcp-Session-Id` under Specification Enhancement Proposal (SEP) SEP-2567 and SEP-2575. Stateful MCP servers issue opaque state handles instead. See [What's new](../whats-new.md).

Three rules govern secrets in MCP specification 2026-07-28:

- **Token passthrough ban.** Since 2025-06-18, the [MCP authorization security considerations](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations) require an MCP server to validate the audience (`aud`) claim and accept only tokens issued for itself. The MCP server must not pass inbound tokens upstream. Passthrough or a static client ID proxy without per-client consent creates a confused deputy vulnerability.
- **No secrets in form-mode elicitation.** Under the [MCP specification 2026-07-28 elicitation rules](https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation), MCP servers must not request passwords, API keys, access tokens, or payment credentials in form mode. Form inputs cross the MCP client and can enter model context or logs. Revision 2025-06-18 banned sensitive elicitation, and 2025-11-25 added URL mode to limit that ban to form mode. Never use URL mode to authorize the MCP client to the MCP server. In [Multi Round-Trip Requests (MRTR)](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr), attackers control `requestState`, so protect its integrity with HMAC or AEAD when it affects authorization, resource access, or business logic.
- **No secrets in mirrored headers.** MCP servers should not annotate passwords, keys, tokens, or personal data with `x-mcp-header`, because intermediaries inspect HTTP headers.

<!-- guide:diagram mcp01-attack -->

Common mistakes expose MCP secrets:

- Hardcoded passwords or API keys in source control or plain-text configuration files.
- Build-time environment variables instead of runtime secret lookups.
- Logging full API responses, headers, or tool outputs that contain tokens.
- Long-lived tokens that never expire, or skipped audience validation.
- Credentials that persist in model context memory, opaque state handles, or retrieval stores.

## The Azure solution

Replace embedded credentials with workload identities and Key Vault.

| Control | Service | Status | Layer |
|---|---|---|---|
| Azure-to-Azure identity | [[svc:managed-identities]] | [[status:managed-identities-uami]] | Identity |
| Secret storage, RBAC, and rotation | [[svc:key-vault]] | [[status:key-vault-rbac]] | Secrets |
| Downstream On-Behalf-Of exchange | [[svc:entra-id]] | [[status:entra-obo]] | Identity |
| Inbound audience validation | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Document prompt-injection safety net | [[svc:prompt-shields]] | [[status:prompt-shields-documents]] | AI safety |

See [Implement on MCP02](mcp02-privilege-escalation.md#implement) for an Azure API Management `validate-azure-ad-token` policy.

**Prefer identity over secrets.** Assign [[cap:managed-identities-uami]] to every Azure-hosted MCP server. It reaches databases, storage, and Azure Key Vault without passwords, keys, or connection strings.

**Centralize static secrets.** Store unavoidable third-party credentials with [[cap:key-vault-rbac]]. Fetch secrets at runtime, never at build time. Schedule rotation, and enable purge protection and Key Vault access logging. Back sensitive keys with hardware security modules where compliance requires them. Maintain a credential lifecycle policy, and audit configurations, endpoints, and stored contexts periodically.

**Use narrowly scoped, short-lived tokens.** Request each token for your MCP server audience with only the scopes its tool needs. Never share tokens across workloads or agents. Microsoft Entra ID access tokens last 60 to 90 minutes by default.

**Exchange tokens with On-Behalf-Of.** Never pass inbound tokens upstream. Validate that `aud` matches your MCP server. Acquire a separate, narrowly scoped downstream token with [[cap:entra-obo]]. Relay Conditional Access claims challenges (`401` with `WWW-Authenticate`) to the caller.

Microsoft Learn does not document [[cap:entra-rfc8693-token-exchange]]. Use the [Microsoft Entra ID On-Behalf-Of flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-on-behalf-of-flow).

**Isolate context and state.** Run credential work in ephemeral execution contexts. Strip tokens and keys from tool outputs and telemetry before they reach logs or the model. Under the [MCP security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices), never treat a state handle as authentication. Store state in [[svc:managed-redis]] under `{tenantId}:{userId}:{handleId}` with a short time-to-live, such as 15 minutes. For user-supplied credentials, use URL-mode elicitation and verify the authenticated user who opens the link.

**Use response inspection as a safety net.** Enable [[cap:prompt-shields-documents]] to flag indirect prompt injection in retrieved content. Apply [[cap:apim-mcp-content-safety]] at the gateway. Treat inspection and redaction as secondary safety nets, not primary controls.

<!-- guide:diagram mcp01-solution -->

### Network security

Isolate Key Vault and restrict MCP server egress:

- Deploy [[svc:key-vault]] with a [[svc:private-link]] so secrets never traverse the public internet.
- Set `publicNetworkAccess` to `Disabled` on Key Vault.
- Route Key Vault traffic through your [[svc:virtual-network]].
- Limit server-side request forgery (SSRF) egress to approved hosts with [[cap:azure-firewall-fqdn]]. Allowlists limit destinations for a leaked managed identity or bearer token, but do not stop the leak.

## Implement

Hold Owner or User Access Administrator on the target resource group to create the RBAC assignment. The Bicep template disables public network access and creates no private endpoint. Add a private endpoint from Network security before you write secrets.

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

Send Key Vault `AuditEvent` diagnostics and MCP logs to [[svc:log-analytics]] to spot abuse and token logging.

Detect Key Vault secret read spikes or denials:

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

Find possible bearer tokens or connection strings in [[svc:app-insights]] traces:

```kusto
AppTraces
| where TimeGenerated > ago(24h)
| where Message matches regex @"(?i)(Bearer\s+[A-Za-z0-9\-._~+/]+=*|Password\s*=|AccountKey\s*=)"
| project TimeGenerated, AppRoleName, OperationId, SeverityLevel
| order by TimeGenerated desc
```

If you suspect a credential or token leak, act in order:

1. Revoke and rotate the exposed Key Vault secret, or revoke the affected user's refresh tokens and sessions in Entra ID. Assume a replayed access token still works at your MCP server until it expires, 60 to 90 minutes by default.
2. Delete affected Managed Redis state and purge conversation history or retrieval entries with the value.
3. Check Key Vault `AuditEvent` and Entra ID sign-in logs for the exposure window to list accessed APIs or records.
4. Switch to a user-assigned managed identity or runtime Key Vault lookup before you restore traffic.

## Review checklist

Run these checks alongside the [MCP implementation security review](../tools/security-review-skill.md) skill:

- [ ] Confirm source control, configuration files, and build-time environment variables hold no passwords, API keys, tokens, or connection strings (skill `MCP01:2025` test).
- [ ] Verify a dedicated application identity, per-request `aud` validation against your MCP server, and zero `Authorization` passthrough (`MCP-01`).
- [ ] Confirm short-lived tokens narrowly scoped to the MCP server, each bound to one user or agent identity (skill `MCP01:2025` test).
- [ ] Verify delegated calls acquire separate downstream tokens with Entra ID On-Behalf-Of, not passthrough (`MCP-01`).
- [ ] Confirm every opaque state handle uses a CSPRNG, binds to `{tenantId}:{userId}:{handleId}`, and never substitutes for authentication (`MCP-02`).
- [ ] Verify no `x-mcp-header` mirrors passwords, API keys, tokens, or personal data into HTTP headers (`MCP-06`).
- [ ] Confirm no `ElicitRequest` collects passwords, API keys, access tokens, or payment credentials in form mode (`MCP-09`).
- [ ] Verify URL-mode elicitation authenticates the user and protects `requestState` with HMAC or AEAD (`MCP-09`).
- [ ] Verify the MCP server redacts secrets from tool outputs, errors, and telemetry before they reach logs or the model.
- [ ] Confirm Key Vault enforces Azure RBAC, purge protection, and disabled public network access. Confirm each stored credential has a rotation owner and schedule.

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
