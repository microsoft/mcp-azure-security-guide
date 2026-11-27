---
risk: MCP10
---

# MCP10: Context Injection and Over-Sharing {#mcp10-context-injection-over-sharing}

## Key takeaways

- Bind every opaque state handle to the verified caller identity with a key pattern such as `{tenantId}:{userId}:{handleId}`, and expire handles with a short time to live (TTL).
- Set `cacheScope: "private"` on user-scoped or tenant-scoped results of the six cacheable MCP methods. Never cache MCP POST responses in a shared gateway cache without tenant and user identity in the key.
- Restrict every state lookup and storage query to the verified tenant and user with Azure Managed Redis key prefixes and Azure Cosmos DB hierarchical partition keys. Add per-tenant Azure Virtual Network instances and Azure Private Link private endpoints when policy requires dedicated network boundaries.
- Keep working contexts ephemeral by default, purge expired contexts and retrieval embeddings, and detect instruction-like content before persisting it to shared memory.
- Treat personally identifiable information (PII) detection and response scanning as a final check, not as an isolation control.

## Real-world scenario

![Multi-tenant sales pipeline data crossing from Company A to Company B through a shared MCP server.](../images/mcp10-scenario.webp)

!!! attack "Scenario: The cross-tenant leak"

    A SaaS company operates a multi-tenant MCP server where multiple customers share the same infrastructure. A sales representative from Company A requests a summary of their sales pipeline. A bug in state-handle lookup maps Company A's context, including customer names, deal sizes, and pricing, to Company B's state handle.

    Later, when an employee from Company B submits an unrelated request, the MCP server retrieves and returns Company A's confidential sales data in the response. A single state-handle error leaks one customer's data to another.

    <!-- guide:seen-in-production -->

## Understanding the risk

Some MCP servers keep application state across requests, such as retrieved data, tool outputs, and intermediate results, and look it up by state handle. The MCP host keeps the conversation history. When context isolation fails, an MCP server can return one user's, workflow's, or tenant's data to another caller. In multi-tenant MCP systems, that failure can expose customer data, PII, intellectual property, or confidential business information even without an attacker.

Context injection compounds over-sharing when untrusted or instruction-like content persists in shared memory, retrieval indexes, or vector stores. Later tool calls from another user or workflow then pull that poisoned content into a new model context.

!!! spec "Changed in 2026-07-28"

    Model Context Protocol (MCP) specification 2026-07-28 removes protocol-level sessions and the `Mcp-Session-Id` header under Specification Enhancement Proposal (SEP) documents SEP-2567 and SEP-2575. Applications now manage multi-request state with server-minted opaque state handles that MCP clients pass as tool arguments. MCP specification 2026-07-28 also adds `ttlMs` and `cacheScope` to cacheable results under SEP-2549. See [What's new](../whats-new.md) for the full list of specification changes.

Two mechanisms affect context isolation under MCP specification 2026-07-28. The [MCP specification 2026-07-28 changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) lists both:

- **Application state handles.** Because MCP specification 2026-07-28 is stateless, an MCP server that needs state across requests mints an opaque state handle and accepts it as a tool argument. According to the [MCP security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices), an MCP server must never treat possession of a state handle as authentication. MCP servers should generate cryptographically random handles and bind every lookup to the verified caller principal from the inbound token. Without tenant and user binding, a mixed-up or stolen handle exposes another tenant's working memory.
- **Shared intermediary caching.** Under the [MCP caching specification](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching), MCP servers must include `ttlMs` (an integer greater than or equal to 0) and `cacheScope` (`"public"` or `"private"`) on `resultType: "complete"` results of six methods: `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, and `resources/read`. Results of `tools/call` carry neither field. Multi Round-Trip Requests (MRTR) retries that carry `inputResponses` or `requestState` must never be cached. Setting `cacheScope: "public"` on a private `resources/read` result or a per-user list lets a shared intermediary cache serve one caller's data to another. Caches must never be shared across authorization contexts, and MCP servers must never rely on `cacheScope` alone for access control.

<!-- guide:diagram mcp10-attack -->

## The Azure solution

Preventing cross-tenant context leakage requires strict isolation at every layer where context is stored, cached, or processed. Detection alone is insufficient.

!!! warning "Architecture responsibility"

    No Azure service knows which tenant owns a piece of context, so your application must enforce the boundary.

| Control | Service | Status | Layer |
|---|---|---|---|
| Validate Microsoft Entra ID tokens and propagate verified tenant claims | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Detect indirect prompt injection in documents and tool outputs | [[svc:prompt-shields]] | [[status:prompt-shields-documents]] | AI safety |
| Monitor AI data security posture across apps and agents | [[svc:purview]] | [[status:purview-dspm]] | Governance |
| Apply audit and sensitive-data classification for Microsoft Agent 365 | [[svc:purview]] | [[status:purview-agent-365]] | Governance |
| Isolate ephemeral state handles under keys scoped to tenant, user, and handle, with short TTLs | [[svc:managed-redis]] | [[status:managed-redis-cache]] | State store |
| Partition persisted context and embeddings per tenant and user | [[svc:cosmos-db]] | [[status:cosmos-db-hierarchical-partition-keys]] | Data store |
| Separate tenant traffic with per-tenant virtual networks | [[svc:virtual-network]] | [[status:virtual-network-isolation]] | Network |
| Restrict backend data stores to private endpoints | [[svc:private-link]] | [[status:private-link-endpoint]] | Network |

### State-handle isolation and ephemeral context

Keep working contexts ephemeral per task, and delete them when the task ends unless persistent memory is explicitly approved. In Managed Redis, prefix every state-handle key with the verified tenant and user identifiers, such as `{tenantId}:{userId}:{handleId}`. Set a short TTL, such as 30 minutes, and never more than 24 hours. Purge expired contexts and retrieval embeddings on schedule.

### Storage-level tenant separation and classification

In Cosmos DB, define hierarchical partition keys such as `/tenantId`, `/userId`, and `/handleId`. Have your MCP server include the verified tenant and user in every query. Cosmos DB then routes each query only to the partitions that hold that tenant's data. A query that omits those keys reads across tenants. Apply the same per-tenant, per-user, and per-workflow namespace separation to vector stores and retrieval indexes. Attach classification tags (`Public`, `Internal`, `Confidential`, `Restricted`) to stored context items so downstream tools can enforce export and sharing rules.

### Gateway identity propagation and caching limits

Configure [[cap:apim-validate-entra-token]] to validate the inbound Entra ID token and forward verified `tid` (tenant ID) and `oid` (object ID) claims to the MCP server. The MCP server must still verify the token and enforce principal binding independently.

!!! warning "API Management caching does not enforce MCP cacheScope"

    API Management [`cache-lookup` and `cache-store` policies](https://learn.microsoft.com/en-us/azure/api-management/cache-lookup-policy) cache only HTTP GET requests, while MCP calls use HTTP POST. No Microsoft documentation states that API Management reads `cacheScope` or `ttlMs`. Policies attached at MCP scope must not read `context.Response.Body`, because MCP streams responses and reading the body breaks the stream. See [Monitor MCP server traffic in API Management](https://learn.microsoft.com/en-us/azure/api-management/monitor-mcp-servers). Do not rely on API Management to enforce `cacheScope`. Set `cacheScope: "private"` in your MCP server for user-scoped cacheable results, and never cache MCP POST responses in a shared gateway cache without tenant and user identity in the key.

### Response inspection and context-injection detection

Scan responses for PII, secrets, tokens, and internal identifiers, and redact matches before returning the response. Use [[cap:prompt-shields-documents]] to detect instruction-like content in untrusted documents and tool outputs before persisting them, and block flagged payloads. Require human approval before exporting, summarizing, or sharing context across agents, and show a preview of reused context.

### Data security posture with Microsoft Purview

Use [[cap:purview-dspm]] to monitor data security posture across AI apps and agents. The earlier "DSPM for AI" experience is now "DSPM for AI (classic)", and [Microsoft Purview Data Security Posture Management](https://learn.microsoft.com/en-us/purview/data-security-posture-management-learn-about) is the current version. For workloads that use Agent 365, [[cap:purview-agent-365]] provides default audit logging, sensitive-data classification, and Compliance Manager assessments. No Purview documentation describes an MCP-specific control, and Microsoft states that data loss prevention (DLP) does not automatically cover arbitrary tool-call parameters. Isolate context in your application.

<!-- guide:diagram mcp10-solution -->

### Network security

For workloads with strict isolation or regulatory requirements, reinforce logical isolation at the network layer:

- Deploy separate virtual networks per tenant when workload isolation policies require dedicated network boundaries.
- Configure per-tenant private endpoints for backend data stores such as Cosmos DB and Managed Redis, and disable public network access.

## Implement

Use these configurations to enforce tenant-bound state handles, `cacheScope` metadata, verified tenant claims, and hierarchical storage partitioning.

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

    Disable key-based local authentication on the Cosmos DB account and assign a Cosmos DB data-plane role to the MCP server's managed identity through [[cap:cosmos-db-rbac]].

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

Send structured telemetry for every state-handle creation, read, denial, and purge event to Azure Monitor Application Insights and Azure Monitor Log Analytics. Forward alerts to Microsoft Sentinel or Microsoft Defender XDR. Include `mcp_event`, `agent_id`, `context_id`, `tenant_id`, `user_id`, `handle_id`, `mcp_method`, and `cache_scope` in custom dimensions so security teams can detect boundary violations. See [[risk:MCP08]] for the base logging fields.

### Detection queries

These Kusto queries expect your MCP server to write `mcp_event`, `tenant_id`, `user_id`, `handle_id`, `mcp_method`, and `cache_scope` as custom dimensions to workspace-based Application Insights (`AppTraces`).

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

1. **Contain the leak.** Disable affected MCP server replicas and delete the affected tenant's items from Cosmos DB. Revoke the tenant's state handles in Managed Redis by deleting `{tenantId}:*` keys with `SCAN` and `UNLINK`. Never run `FLUSHALL`.
2. **Invalidate shared caches.** If a response sent `cacheScope: "public"` in error, purge intermediary cache entries for the affected `resources/read` or list endpoints.
3. **Scope the exposure.** Query Log Analytics for all `state_handle_read` and `resources/read` events tied to the affected `handle_id` or `tenant_id` across the incident window, and correlate them with Defender XDR or Sentinel alerts.
4. **Remediate and verify.** Fix the key-scoping, partition-key, or `cacheScope` defect, add negative cross-tenant tests to CI, and rotate any credentials or tokens that appeared in leaked context.

## Review checklist

Use these checks during architecture and code reviews. Control identifiers match the [MCP implementation security review](../tools/security-review-skill.md) skill.

- [ ] Authenticate and authorize every request independently, and never treat possession of a state handle as authentication (`MCP-01`, `MCP-02`).
- [ ] Generate opaque state handles with a cryptographically secure random number generator (CSPRNG) and bind every lookup to the verified caller principal under a key pattern such as `{tenantId}:{userId}:{handleId}` (`MCP-02`).
- [ ] Return HTTP 405 on `GET` and `DELETE` requests to the MCP endpoint and ignore incoming legacy `Mcp-Session-Id` headers (`MCP-02`).
- [ ] Return `ttlMs` and `cacheScope: "private"` on `resultType: "complete"` responses for all user-scoped or tenant-scoped results of `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, and `resources/read` (`MCP-07`).
- [ ] Verify that shared intermediaries never cache `tools/call` responses or MRTR retries that carry `inputResponses` or `requestState` (`MCP-07`).
- [ ] Confirm that API Management policies do not read `context.Response.Body` at MCP scope and do not cache MCP POST responses without tenant and user identity in the key.
- [ ] Use hierarchical tenant partition keys in Cosmos DB, include the verified tenant and user in every query, and enforce per-tenant namespaces in vector stores and retrieval indexes (`MCP10:2025`).
- [ ] Keep working contexts ephemeral with bounded TTLs (30 minutes default, 24 hours maximum) and automated purge jobs for expired contexts and embeddings (`MCP10:2025`).
- [ ] Detect prompt attacks in untrusted tool outputs and documents with Prompt Shields before persisting context, and redact PII, secrets, tokens, and internal identifiers before returning responses (`MCP10:2025`).
- [ ] Require human approval before exporting, summarizing, or sharing context across agents, and log agent ID, context ID, read, write, and purge events to centralized monitoring (`MCP10:2025`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
