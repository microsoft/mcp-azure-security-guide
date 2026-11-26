---
risk: MCP01
---

# MCP01: Token Mismanagement and Secret Exposure {#mcp01-token-mismanagement-secret-exposure}

## Key takeaways

- Use [[svc:managed-identities]] for Azure-to-Azure authentication instead of passwords, keys, or connection strings.
- Store unavoidable third-party credentials in [[svc:key-vault]] with Azure RBAC, runtime retrieval, automatic rotation, and audit logging.
- Enforce the token passthrough ban by accepting only tokens issued for your MCP server and acquiring separate downstream tokens through [[cap:entra-obo]].
- Never collect passwords, API keys, or tokens through form-mode elicitation. Use URL-mode elicitation instead.
- Keep credentials out of model context, logs, and opaque state handles, and set short expirations on [[svc:redis]] state.
- Restrict Key Vault to private traffic over an [[svc:virtual-network]] with an [[svc:private-link]].

## Real-world scenario

![Diagram showing a developer committing hardcoded secret keys to a public GitHub repository where an attacker retrieves them](../images/mcp01-scenario.webp)

!!! attack "Scenario: The accidental GitHub leak"

    Nelson is a developer building an MCP server that connects to his company's customer database. To test his setup, he hardcodes the database password directly in his code:

    `connection_string = 'Server=prod;Password=SuperSecret123'`

    He commits the code to GitHub. Within hours, automated bots scanning public repositories find the credential. By morning, attackers have downloaded the entire customer database with names, emails, and purchase history, and are demanding ransom. What began as a temporary shortcut results in a full compromise of sensitive customer data.

    <!-- guide:seen-in-production -->

## Understanding the risk

MCP servers require credentials to access databases, APIs, and downstream services. When you store secrets in source code, plain-text configuration files, build-time environment variables, or unredacted logs, attackers can steal them and reach every connected backend. Because an MCP server often acts as a high-privilege hub across multiple tools and services, one exposed credential creates a wide blast radius.

MCP also creates contextual secret leakage. Secrets passed in tool arguments, tool outputs, or opaque state handles can enter the model context window, conversation history, telemetry logs, or retrieval stores. An attacker or another user can then extract those credentials through a crafted prompt.

!!! spec "Changed in 2026-07-28"

    Model Context Protocol (MCP) specification 2026-07-28 removes protocol-level sessions and the `Mcp-Session-Id` header under Specification Enhancement Proposal (SEP) entries SEP-2567 and SEP-2575. Servers that need state across requests now mint an opaque state handle instead of maintaining a protocol session. Read the [What's new](../whats-new.md) summary for the full list of 2026-07-28 changes.

Three protocol rules directly govern secret handling in MCP specification 2026-07-28:

- **Token passthrough ban and confused deputy defense.** Under the [MCP authorization security considerations](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations), required since 2025-06-18 and carried forward in 2026-07-28, an MCP server must accept only tokens issued for itself after audience (`aud`) claim validation. It must not pass the client's inbound token to an upstream API. Forwarding a caller's token or proxying requests with a static client ID without per-client consent creates a confused deputy vulnerability.
- **No secrets in form-mode elicitation.** Under the [MCP elicitation specification](https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation), required since 2025-06-18 and unchanged in 2026-07-28, servers must not use form-mode elicitation to request passwords, API keys, access tokens, or payment credentials. Form inputs flow through the MCP client and can enter model context or logs. Servers must use URL-mode elicitation for sensitive inputs, and URL mode is not for authorizing the MCP client's access to the MCP server. In 2026-07-28 [Multi Round-Trip Requests (MRTR)](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr), `requestState` is attacker-controlled input that servers must integrity-protect with HMAC or AEAD when it affects authorization or business logic.
- **No secrets in mirrored headers.** Servers should not annotate passwords, keys, tokens, or personal data with `x-mcp-header` because gateways and intermediaries inspect HTTP headers.

<!-- guide:diagram mcp01-attack -->

Common mistakes that expose MCP secrets include:

- Hardcoding passwords or API keys directly in source control or plain-text configuration files.
- Injecting secrets at build time instead of runtime.
- Logging full API responses, headers, or tool outputs that contain tokens.
- Using long-lived tokens that never expire or skipping audience validation.
- Allowing credentials to persist in model context memory, opaque state handles, or vector stores.

## The Azure solution

Azure separates workload identity from application code and isolates unavoidable secrets inside a private vault.

| Control | Service | Status | Layer |
|---|---|---|---|
| Passwordless Azure-to-Azure identity | [[svc:managed-identities]] | [[status:managed-identities-uami]] | Identity |
| Centralized secret storage, RBAC, and rotation | [[svc:key-vault]] | [[status:key-vault-rbac]] | Secrets |
| Downstream delegated token exchange (On-Behalf-Of) | [[svc:entra-id]] | [[status:entra-obo]] | Identity |
| Inbound token audience validation | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Document prompt-injection inspection (safety net) | [[svc:prompt-shields]] | [[status:prompt-shields-documents]] | AI safety |
| RFC 8693 token exchange grant | [[svc:entra-id]] | [[status:entra-rfc8693-token-exchange]] | Identity |

**Prefer identity over secrets.** Assign [[cap:managed-identities-uami]] to every Azure-hosted MCP server. Azure services trust that identity directly, so your server accesses databases, storage, and Key Vault without passwords, keys, or connection strings.

**Centralize unavoidable secrets and enforce lifecycle governance.** When a tool must call a third-party API with a static credential, store the secret in [[svc:key-vault]] with [[cap:key-vault-rbac]]. Retrieve the secret at runtime and never inject it at build time. Enable automatic secret rotation, purge protection, and Key Vault access logging, and back sensitive keys with hardware security modules where compliance requires it. Pair technical controls with a credential lifecycle policy and periodic audits of configurations, endpoints, and stored contexts.

**Acquire separate downstream tokens with On-Behalf-Of.** Never pass the caller's inbound access token upstream. Validate the token `aud` claim for your MCP server, then use [[cap:entra-obo]] to exchange it for a separate, narrowly scoped downstream token. Relay any Conditional Access claims challenge (`401` with `WWW-Authenticate`) back to the caller. Support for [[cap:entra-rfc8693-token-exchange]] in Entra ID is not yet verified in Microsoft Learn documentation, so use the documented [Microsoft Entra ID On-Behalf-Of flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-on-behalf-of-flow).

**Isolate secrets from model context and state handles.** Use ephemeral execution contexts for any operation that touches credentials, and redact tokens and keys from tool outputs and telemetry before they reach the model context window or logs. Under the [MCP security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices), never treat possession of a state handle as authentication. Store any multi-request state handles in [[svc:redis]] keyed by `{tenantId}:{userId}:{handleId}` with short time-to-live values so leaked handles expire quickly. When a workflow requires user-supplied credentials, use URL-mode elicitation and verify the authenticated user who opens the link.

**Use response inspection as a safety net.** Enable [[cap:prompt-shields-documents]] to flag indirect prompt-injection attempts that try to extract secrets from retrieved content, and apply [[cap:apim-mcp-content-safety]] at the gateway. Treat inspection and redaction as secondary safety nets rather than primary controls.

<!-- guide:diagram mcp01-solution -->

### Network security

- Deploy [[svc:key-vault]] with an [[svc:private-link]] so secrets never traverse the public internet.
- Set `publicNetworkAccess` to `Disabled` on Key Vault to block public connections.
- Route MCP server traffic to Key Vault through your [[svc:virtual-network]].
- Restrict outbound MCP server egress with [[cap:azure-firewall-fqdn]] so an SSRF bug cannot send a managed identity token or bearer token to an attacker-controlled host.

## Implement

Before you deploy the Bicep template, ensure you have Owner or User Access Administrator permissions on the target resource group so Azure can create the RBAC role assignment.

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
    from azure.identity import ManagedIdentityCredential
    from azure.keyvault.secrets import SecretClient

    REDACTED_KEYS = frozenset({"authorization", "api_key", "password", "token", "secret"})


    def get_runtime_secret(secret_name: str) -> str:
        """Retrieve a third-party secret from Key Vault using a user-assigned managed identity."""
        vault_url = os.environ["KEY_VAULT_URL"]
        client_id = os.environ["AZURE_CLIENT_ID"]
        credential = ManagedIdentityCredential(client_id=client_id)
        client = SecretClient(vault_url=vault_url, credential=credential)
        return client.get_secret(secret_name).value


    def redact_tool_output(payload: dict[str, object]) -> dict[str, object]:
        """Strip secret-bearing fields before returning tool results to the model context."""
        return {
            key: ("[REDACTED]" if key.lower() in REDACTED_KEYS else value)
            for key, value in payload.items()
        }
    ```

## Detect and respond

Send Key Vault `AuditEvent` diagnostics and MCP server application logs to [[svc:log-analytics]] so you can spot credential abuse and accidental token logging.

Detect spikes in Key Vault secret reads or unauthorized read attempts:

```kusto
AzureDiagnostics
| where ResourceProvider == "MICROSOFT.KEYVAULT"
| where OperationName in ("SecretGet", "SecretList")
| summarize
    TotalCalls = count(),
    DeniedCalls = countif(httpStatusCode_d in (401, 403))
    by CallerIPAddress, identity_claim_oid_g, bin(TimeGenerated, 15m)
| where DeniedCalls > 0 or TotalCalls > 50
| order by TimeGenerated desc
```

Detect potential bearer tokens or connection strings written to [[svc:app-insights]] traces:

```kusto
AppTraces
| where TimeGenerated > ago(24h)
| where Message matches regex @"(?i)(Bearer\s+[A-Za-z0-9\-._~+/]+=*|Password\s*=|AccountKey\s*=)"
| project TimeGenerated, AppRoleName, OperationId, SeverityLevel
| order by TimeGenerated desc
```

If you suspect a credential or token has leaked, take these steps in order:

1. Revoke and rotate the exposed secret in Key Vault or invalidate the compromised token and refresh tokens in Entra ID.
2. Delete affected state handles from Cache for Redis and purge any conversation history or retrieval index entries that captured the value.
3. Review Key Vault `AuditEvent` logs and Entra ID sign-in logs for the exposure window to determine which downstream APIs or records the credential accessed.
4. Replace the leaked credential path with a user-assigned managed identity or runtime Key Vault lookup before restoring traffic.

## Review checklist

Use this checklist alongside `skills/mcp-implementation-security-review/SKILL.md` when reviewing an MCP server:

- [ ] Confirm no passwords, API keys, tokens, or connection strings exist in source control, configuration files, or build-time environment variables (`MCP-01`).
- [ ] Verify the MCP server uses a dedicated application identity, validates its own `aud` claim on every request, and never forwards the caller's inbound `Authorization` header to upstream APIs (`MCP-01`).
- [ ] Verify delegated downstream calls use Microsoft Entra ID On-Behalf-Of to acquire a separate token rather than token passthrough (`MCP-01`).
- [ ] Confirm every opaque state handle uses a CSPRNG, is bound to `{tenantId}:{userId}:{handleId}`, and is never accepted as authentication (`MCP-02`).
- [ ] Verify no `x-mcp-header` schema annotation mirrors passwords, API keys, tokens, or personal data into HTTP headers (`MCP-06`).
- [ ] Confirm no `ElicitRequest` uses form mode to collect passwords, API keys, access tokens, or payment credentials (`MCP-09`).
- [ ] Verify URL-mode elicitation authenticates the user and protects `requestState` integrity with HMAC or AEAD (`MCP-09`).
- [ ] Verify tool outputs, error messages, and telemetry redact secrets before they enter model context or logs, and confirm Key Vault enforces RBAC, automatic rotation, purge protection, and disabled public network access.

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
