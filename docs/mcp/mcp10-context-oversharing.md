---
risk: MCP10
---

# MCP10: Context Injection and Over-Sharing {#mcp10-context-injection-over-sharing}

## Key takeaways

- Bind opaque state handles to verified callers with keys such as `{tenantId}:{userId}:{handleId}`. Expire handles after a short time to live (TTL).
- Set `cacheScope: "private"` on user-scoped or tenant-scoped results of the 6 cacheable MCP methods. Never cache MCP POST responses in a shared gateway cache without tenant and user identity in the key.
- Scope every state lookup and storage query to the verified tenant and user. Use Azure Managed Redis key prefixes and Azure Cosmos DB hierarchical partition keys. Add per-tenant Azure Virtual Network instances and Azure Private Link private endpoints when policy requires dedicated network boundaries.
- Keep task contexts ephemeral by default, purge expired contexts and retrieval embeddings, and detect instruction-like content before shared-memory storage.
- Treat personally identifiable information (PII) detection and response scanning as a final check, not isolation.

## Real-world scenario

![Multi-tenant sales pipeline data crossing from Company A to Company B through a shared MCP server.](../images/mcp10-scenario.webp)

!!! attack "Scenario: The cross-tenant leak"

    A SaaS company operates a multi-tenant MCP server where multiple customers share the same infrastructure. A sales representative from Company A requests a summary of their sales pipeline. A state-handle lookup bug maps Company A's context, such as customer names, deal sizes, and pricing, to Company B's state handle.

    Later, when an employee from Company B submits an unrelated request, the MCP server retrieves and returns Company A's confidential sales data in the response. One state-handle error leaks customer data across tenants.

    <!-- guide:seen-in-production -->

## Understanding the risk

Some MCP servers keep retrieved data, tool outputs, and intermediate results across requests under a state handle. The MCP host keeps conversation history. When isolation fails, an MCP server can return one user's, workflow's, or tenant's data to another caller. In multi-tenant MCP systems, that failure can expose customer data, PII, intellectual property, or confidential business information even without an attacker.

Context injection worsens leaks when untrusted or instruction-like content persists in shared memory, retrieval indexes, or vector stores. Later tool calls from another user or workflow pull that poisoned content into a new model context.

!!! spec "Changed in 2026-07-28"

    Model Context Protocol (MCP) specification 2026-07-28 removes protocol-level sessions and `Mcp-Session-Id` under Specification Enhancement Proposal (SEP) SEP-2567 and SEP-2575. SEP-2549 adds `ttlMs` and `cacheScope` to cacheable results. See [What's new](../whats-new.md).

The [MCP specification 2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) lists 2 isolation mechanisms:

- **Application state handles.** MCP servers that need state across requests mint opaque state handles that MCP clients pass as tool arguments. Under [MCP security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices), MCP servers must never treat a state handle as authentication. They should mint cryptographically random handles and bind lookups to the verified token principal. Without tenant and user checks, a mixed-up or stolen handle exposes another tenant's stored state.
- **Shared intermediary caching.** Under the [MCP caching specification](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching), MCP servers must return `ttlMs` (integer 0 or higher) and `cacheScope` (`"public"` or `"private"`) on `resultType: "complete"` results of 6 methods: `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, and `resources/read`. `tools/call` carries neither. Caches must never store Multi Round-Trip Requests (MRTR) retries with `inputResponses` or `requestState`. A `cacheScope: "public"` value on a private `resources/read` result or per-user list lets a shared intermediary cache serve one caller's data to another. Caches must never span authorization contexts, and MCP servers must never rely on `cacheScope` alone for access control.

<!-- guide:diagram mcp10-attack -->

## The Azure solution

Preventing cross-tenant context leakage requires strict isolation at every layer where context is stored, cached, or processed. Detection alone is insufficient.

!!! warning "Architecture responsibility"

    Enforce tenant boundaries in your application. No Azure service knows which tenant owns context data.

| Control | Service | Status | Layer |
|---|---|---|---|
| Validate Microsoft Entra ID tokens and forward tenant claims | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Detect indirect prompt injection in documents and tool outputs | [[svc:prompt-shields]] | [[status:prompt-shields-documents]] | AI safety |
| Monitor AI data security posture across apps and agents | [[svc:purview]] | [[status:purview-dspm]] | Governance |
| Audit and classify sensitive data for Microsoft Agent 365 | [[svc:purview]] | [[status:purview-agent-365]] | Governance |
| Isolate state handles by tenant, user, and handle with short TTLs | [[svc:managed-redis]] | [[status:managed-redis-cache]] | State store |
| Partition persisted context and embeddings per tenant and user | [[svc:cosmos-db]] | [[status:cosmos-db-hierarchical-partition-keys]] | Data store |
| Separate tenant traffic with per-tenant virtual networks | [[svc:virtual-network]] | [[status:virtual-network-isolation]] | Network |
| Restrict backend data stores to private endpoints | [[svc:private-link]] | [[status:private-link-endpoint]] | Network |

### State-handle isolation and ephemeral context

Keep task contexts ephemeral and delete them when tasks end unless explicit approval allows persistent memory. In Managed Redis, prefix keys with verified tenant and user IDs, such as `{tenantId}:{userId}:{handleId}`. Set a short TTL, such as 30 minutes, never over 24 hours. Purge expired contexts and retrieval embeddings on schedule.

### Storage-level tenant separation and classification

In Cosmos DB, use hierarchical partition keys such as `/tenantId`, `/userId`, and `/handleId`. Include verified tenant and user keys in every query so Cosmos DB reads only that tenant's partitions. Queries without those keys read across tenants. Use per-tenant, per-user, and per-workflow namespaces in vector stores and retrieval indexes. Tag stored context as `Public`, `Internal`, `Confidential`, or `Restricted` so downstream tools enforce export and disclosure rules.

### Gateway identity propagation and caching limits

Validate inbound Entra ID tokens with [[cap:apim-validate-entra-token]]. Forward verified `tid` (tenant ID) and `oid` (object ID) claims to the MCP server. The MCP server must verify tokens and bind lookups to the verified principal independently.

!!! warning "API Management caching does not enforce MCP cacheScope"

    Do not rely on API Management to enforce `cacheScope`. Its [`cache-lookup` and `cache-store` policies](https://learn.microsoft.com/en-us/azure/api-management/cache-lookup-policy) cache only HTTP GET, while MCP uses HTTP POST. No Microsoft docs state API Management reads `cacheScope` or `ttlMs`.

    MCP-scope policies must not read `context.Response.Body`, because body reads break streamed MCP responses. See [Monitor MCP server traffic in API Management](https://learn.microsoft.com/en-us/azure/api-management/monitor-mcp-servers). Set `cacheScope: "private"` on user-scoped cacheable results in your MCP server. Never cache MCP POST responses in a shared gateway cache without tenant and user identity in the key.

### Response inspection and context-injection detection

Scan responses for PII, secrets, tokens, and internal identifiers, and redact matches before you return the response. Block instruction-like content in untrusted documents and tool outputs before you store them. Detect those attacks with [[cap:prompt-shields-documents]]. Require human approval before you export, summarize, or share context across agents, and show a preview of reused context.

### Data security posture with Microsoft Purview

Monitor AI data security posture with [[cap:purview-dspm]]. [Microsoft Purview Data Security Posture Management](https://learn.microsoft.com/en-us/purview/data-security-posture-management-learn-about) replaces "DSPM for AI", now named "DSPM for AI (classic)". For Agent 365 workloads, [[cap:purview-agent-365]] provides default audit logging, sensitive-data classification, and Compliance Manager assessments. Purview documents no MCP-specific control, and Microsoft states data loss prevention (DLP) does not automatically cover arbitrary tool-call parameters. Isolate context in your application.

<!-- guide:diagram mcp10-solution -->

### Network security

Add network isolation for strict or regulated workloads:

- Deploy one virtual network per tenant when policy requires dedicated network boundaries.
- Use per-tenant private endpoints for backend data stores such as Cosmos DB and Managed Redis, and disable public network access.

## Implement

Apply these configurations for tenant-bound state handles, `cacheScope` metadata, verified tenant claims, and hierarchical partitions.

=== "Python"

    ```python
    import secrets
    from typing import Any

    DEFAULT_TTL_SECONDS = 1800  # 30 minutes


    def state_key(tenant_id: str, user_id: str, handle_id: str) -> str:
        """Build a tenant- and user-bound Redis key for an opaque state handle.

        tenant_id and user_id must come from the validated token's tid and oid
        claims, never from the request.
        """
        if not tenant_id or not user_id or not handle_id:
            raise ValueError("tenant_id, user_id, and handle_id are required")
        return f"{tenant_id}:{user_id}:{handle_id}"


    def mint_state_handle(
        redis_client: Any,
        tenant_id: str,
        user_id: str,
        payload: str,
        ttl_seconds: int = DEFAULT_TTL_SECONDS,
    ) -> str:
        """Create a CSPRNG state handle bound to the verified caller principal."""
        handle_id = secrets.token_urlsafe(32)
        key = state_key(tenant_id, user_id, handle_id)
        redis_client.set(key, payload, ex=ttl_seconds)
        return handle_id


    def read_state_handle(
        redis_client: Any,
        tenant_id: str,
        user_id: str,
        handle_id: str,
    ) -> str:
        """Read state only when the verified token principal matches the key.

        Assumes redis_client is configured with decode_responses=True.
        """
        key = state_key(tenant_id, user_id, handle_id)
        value = redis_client.get(key)
        if value is None:
            raise PermissionError("State handle not found for this caller")
        return value


    def build_private_resource_result(uri: str, text: str) -> dict[str, Any]:
        """Return a cacheable resources/read result scoped to one authorization context."""
        return {
            "resultType": "complete",
            "ttlMs": 60_000,
            "cacheScope": "private",
            "contents": [{"uri": uri, "mimeType": "text/plain", "text": text}],
        }
    ```

=== "API Management policy"

    ```xml
    <!-- Propagate verified tenant and user claims from Entra ID.
         Do not use cache-lookup or context.Response.Body on MCP POST endpoints. -->
    <inbound>
      <base />
      <validate-azure-ad-token
          tenant-id="{{entra-tenant-id}}"
          header-name="Authorization"
          failed-validation-httpcode="401"
          failed-validation-error-message="Unauthorized"
          output-token-variable-name="jwt">
        <audiences>
          <audience>{{mcp-audience}}</audience>
        </audiences>
      </validate-azure-ad-token>
      <set-header name="x-tenant-id" exists-action="override">
        <value>@(((Jwt)context.Variables["jwt"]).Claims.GetValueOrDefault("tid", ""))</value>
      </set-header>
      <set-header name="x-user-oid" exists-action="override">
        <value>@(((Jwt)context.Variables["jwt"]).Claims.GetValueOrDefault("oid", ""))</value>
      </set-header>
    </inbound>
    ```

=== "Bicep"

    Disable key-based local authentication on Cosmos DB. Assign a data-plane role to the MCP server managed identity with [[cap:cosmos-db-rbac]].

    ```bicep
    param location string = resourceGroup().location
    param cosmosAccountName string
    param databaseName string = 'mcpContext'
    param containerName string = 'stateHandles'

    resource cosmosAccount 'Microsoft.DocumentDB/databaseAccounts@2024-11-15' = {
      name: cosmosAccountName
      location: location
      kind: 'GlobalDocumentDB'
      properties: {
        databaseAccountOfferType: 'Standard'
        publicNetworkAccess: 'Disabled'
        disableLocalAuth: true
        locations: [
          {
            locationName: location
            failoverPriority: 0
          }
        ]
      }
    }

    resource sqlDatabase 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases@2024-11-15' = {
      parent: cosmosAccount
      name: databaseName
      properties: {
        resource: {
          id: databaseName
        }
      }
    }

    resource contextContainer 'Microsoft.DocumentDB/databaseAccounts/sqlDatabases/containers@2024-11-15' = {
      parent: sqlDatabase
      name: containerName
      properties: {
        resource: {
          id: containerName
          defaultTtl: 1800
          partitionKey: {
            paths: [
              '/tenantId'
              '/userId'
              '/handleId'
            ]
            kind: 'MultiHash'
            version: 2
          }
        }
      }
    }
    ```

## Detect and respond

Log state-handle create, read, denial, and purge events to Azure Monitor Application Insights and Azure Monitor Log Analytics. Forward alerts to Microsoft Sentinel or Microsoft Defender XDR. Add `mcp_event`, `agent_id`, `context_id`, `tenant_id`, `user_id`, `handle_id`, `mcp_method`, and `cache_scope` as custom dimensions to detect boundary violations. See [[risk:MCP08]] for the base logging fields.

### Detection queries

These Kusto queries expect `mcp_event`, `tenant_id`, `user_id`, `handle_id`, `mcp_method`, and `cache_scope` in workspace-based Application Insights (`AppTraces`) custom dimensions.

=== "State-handle boundary violations"

    ```kusto
    // Detect callers presenting a state handle that does not match their verified tenant or user.
    AppTraces
    | where TimeGenerated > ago(24h)
    | extend
        mcpEvent = tostring(Properties["mcp_event"]),
        tenantId = tostring(Properties["tenant_id"]),
        userId = tostring(Properties["user_id"]),
        handleId = tostring(Properties["handle_id"])
    | where mcpEvent == "state_handle_denied"
    | summarize
        DeniedCount = count(),
        DistinctHandles = dcount(handleId)
        by tenantId, userId, bin(TimeGenerated, 15m)
    | where DeniedCount >= 3 or DistinctHandles >= 2
    | order by DeniedCount desc
    ```

=== "Public cacheScope on authenticated methods"

    ```kusto
    // Flag cacheScope="public" returned on user-scoped or authenticated cacheable methods.
    AppTraces
    | where TimeGenerated > ago(24h)
    | extend
        mcpMethod = tostring(Properties["mcp_method"]),
        cacheScope = tostring(Properties["cache_scope"]),
        tenantId = tostring(Properties["tenant_id"])
    | where mcpMethod in ("resources/read", "tools/list", "resources/list", "prompts/list")
    | where isnotempty(tenantId) and cacheScope == "public"
    | summarize PublicResponses = count() by mcpMethod, tenantId, bin(TimeGenerated, 1h)
    | order by PublicResponses desc
    ```

### Response steps

1. **Contain the leak.** Disable affected MCP server replicas and delete the affected tenant's Cosmos DB items. Delete Managed Redis `{tenantId}:*` state-handle keys with `SCAN` and `UNLINK`. Never run `FLUSHALL`.
2. **Invalidate shared caches.** If a response sent `cacheScope: "public"` in error, purge intermediary caches for affected `resources/read` or list endpoints.
3. **Scope the exposure.** Query Log Analytics for all `state_handle_read` and `resources/read` events on the affected `handle_id` or `tenant_id` during the incident window. Correlate with Defender XDR or Sentinel alerts.
4. **Remediate and verify.** Fix the key-prefix, partition-key, or `cacheScope` defect. Add negative cross-tenant CI tests. Rotate any credentials or tokens from leaked context.

## Review checklist

Use these review checks. Control IDs match the [MCP implementation security review](../tools/security-review-skill.md) skill.

- [ ] Authenticate and authorize every request independently. Never treat a state handle as authentication (`MCP-01`, `MCP-02`).
- [ ] Mint opaque state handles with a cryptographically secure random number generator (CSPRNG). Bind lookups to verified callers under keys such as `{tenantId}:{userId}:{handleId}` (`MCP-02`).
- [ ] Return HTTP 405 on `GET` and `DELETE` at the MCP endpoint and ignore legacy `Mcp-Session-Id` headers (`MCP-02`).
- [ ] Return `ttlMs` and `cacheScope: "private"` on `resultType: "complete"` results for all user-scoped or tenant-scoped `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, and `resources/read` (`MCP-07`).
- [ ] Verify shared intermediaries never cache `tools/call` responses or MRTR retries with `inputResponses` or `requestState` (`MCP-07`).
- [ ] Confirm API Management policies never read `context.Response.Body` at MCP scope. Never cache MCP POST responses without tenant and user identity in the key.
- [ ] Use Cosmos DB hierarchical tenant partition keys with verified tenant and user in every query. Enforce per-tenant namespaces in vector stores and retrieval indexes (`MCP10:2025`).
- [ ] Keep task contexts ephemeral with bounded TTLs (30 minutes default, 24 hours maximum). Purge expired contexts and embeddings automatically (`MCP10:2025`).
- [ ] Detect prompt attacks in untrusted tool outputs and documents with Prompt Shields before storage. Redact PII, secrets, tokens, and internal identifiers before you return responses (`MCP10:2025`).
- [ ] Require human approval before you export, summarize, or share context across agents. Log agent ID, context ID, read, write, and purge events centrally (`MCP10:2025`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
