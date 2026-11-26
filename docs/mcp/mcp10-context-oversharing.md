---
risk: MCP10
---

# MCP10: Context Injection and Over-Sharing {#mcp10-context-injection-over-sharing}

## Key takeaways

- Bind every application state handle to the verified caller identity using a key pattern such as `{tenantId}:{userId}:{handleId}`, and expire handles with short TTLs.
- Set `cacheScope: "private"` on user-scoped or tenant-scoped results of the six cacheable MCP methods, and never cache MCP POST responses in a shared gateway cache without tenant and user identity in the key.
- Enforce tenant boundaries at the storage and network layers with Azure Cosmos DB hierarchical partition keys, tenant-scoped Azure Cache for Redis keys, and per-tenant virtual networks and private endpoints.
- Keep contexts ephemeral by default, purge expired context and retrieval embeddings, and filter instruction-like content before it persists in shared memory.
- Treat PII detection and response scanning as a last-resort safety net rather than a primary isolation control.

## Real-world scenario

![Multi-tenant sales pipeline data crossing from Company A to Company B through a shared MCP server](../images/mcp10-scenario.webp)

!!! attack "Scenario: The cross-tenant leak"

    A SaaS company operates a multi-tenant MCP server where multiple customers share the same infrastructure. A sales representative from Company A requests a summary of their sales pipeline. Because of a flaw in application state-handle lookup, Company A's context, which includes customer names, deal sizes, and pricing, is mistakenly associated with Company B's state handle.

    Later, when an employee from Company B submits an unrelated request, the MCP server retrieves and returns Company A's confidential sales data in the response. A single state-handle error causes a cross-tenant data breach across organizational boundaries.

    <!-- guide:seen-in-production -->

## Understanding the risk

MCP servers maintain context as working memory that includes conversation history, retrieved data, tool outputs, and intermediate results. When context isolation fails, information from one user, workflow, or tenant can be returned to another. In multi-tenant MCP systems, this failure can expose customer data, PII, intellectual property, or confidential business information, even without a malicious actor.

Context injection compounds over-sharing by persisting untrusted or instruction-like content in shared memory, retrieval indexes, or vector stores. Later tool calls from another user or workflow then pull that poisoned content into a new model context.

!!! spec "Changed in 2026-07-28"

    Model Context Protocol (MCP) specification 2026-07-28 removes protocol-level sessions and the `Mcp-Session-Id` header under Specification Enhancement Proposal (SEP) SEP-2567 and SEP-2575. Multi-request state is now an application concern handled through server-minted opaque state handles passed as tool arguments. MCP specification 2026-07-28 also adds `ttlMs` and `cacheScope` to cacheable results (SEP-2549). See [What's new](../whats-new.md) for the full list of specification changes.

Two protocol-level boundaries govern context isolation in [MCP specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog):

- **Application state handles.** Because MCP specification 2026-07-28 is stateless, servers that need state across requests mint an opaque state handle and accept it as an explicit tool argument. Per the [MCP security best practices](https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices), servers must never treat possession of a state handle as authentication. Servers should generate cryptographically random handles and bind every lookup to the verified caller principal from the inbound token. Without tenant and user binding, a handle mix-up or leaked handle leaks another tenant's working memory.
- **Shared intermediary caching.** Under the [MCP caching specification](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching), `ttlMs` (an integer greater than or equal to 0) and `cacheScope` (`"public"` or `"private"`) are required on `resultType: "complete"` results of six methods: `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, and `resources/read`. Results of `tools/call` carry neither field, and Multi Round-Trip Requests (MRTR) retries carrying `inputResponses` or `requestState` must never be cached. Setting `cacheScope: "public"` on a private `resources/read` result or a per-user list result allows a shared intermediary cache to serve one caller's data to another caller. Caches must never be shared across authorization contexts, and servers must never rely on `cacheScope` alone for access control.

<!-- guide:diagram mcp10-attack -->

## The Azure solution

Preventing cross-tenant context leakage requires strict isolation at every layer where context is stored, cached, or processed. Detection alone is insufficient.

!!! warning "Architecture responsibility"

    Azure does not provide built-in semantic understanding of who data belongs to. Preventing cross-tenant leakage is primarily an architecture responsibility.

| Control | Service | Status | Layer |
|---|---|---|---|
| Validate Microsoft Entra ID tokens and propagate verified tenant claims | [[svc:apim]] | [[status:apim-validate-entra-token]] | Gateway |
| Enforce MCP content safety at the gateway | [[svc:apim]] | [[status:apim-mcp-content-safety]] | Gateway |
| Detect indirect prompt injection in documents and tool outputs | [[svc:prompt-shields]] | [[status:prompt-shields-documents]] | AI safety |
| Monitor AI data security posture across apps and agents | [[svc:purview]] | [[status:purview-dspm]] | Governance |
| Apply audit and sensitive-data classification for Agent 365 | [[svc:purview]] | [[status:purview-agent-365]] | Governance |
| Automatic DLP on arbitrary MCP tool-call parameters | [[svc:purview]] | [[status:purview-mcp-dlp]] | Governance |
| Isolate ephemeral state handles with tenant-scoped keys and TTLs | [[svc:redis]] | Architecture control | State store |
| Partition persisted context and embeddings per tenant and user | [[svc:cosmos-db]] | Architecture control | Data store |
| Separate tenant traffic with per-tenant networks and private endpoints | [[svc:virtual-network]], [[svc:private-link]] | Architecture control | Network |

**State-handle isolation and ephemeral context.** Keep working contexts ephemeral per task and delete them when the task ends unless persistent memory is explicitly approved. In Azure Cache for Redis, prefix every state-handle key with the verified tenant and user identifiers, such as `{tenantId}:{userId}:{handleId}`, and enforce short TTLs such as 30 minutes (and no longer than 24 hours for longer-lived stores). Purge expired contexts and retrieval embeddings on schedule.

**Storage-level tenant separation and classification.** In Azure Cosmos DB, configure hierarchical partition keys such as `/tenantId`, `/userId`, and `/handleId` so queries from one tenant cannot cross into another tenant's partition. Apply the same per-tenant, per-user, and per-workflow namespace separation to vector stores and retrieval indexes. Attach classification tags (`Public`, `Internal`, `Confidential`, `Restricted`) to stored context items so downstream tools can enforce export and sharing rules.

**Gateway identity propagation and caching limits.** Configure [[cap:apim-validate-entra-token]] to validate the inbound Microsoft Entra ID token and forward verified `tid` (tenant ID) and `oid` (object ID) claims to the MCP server. The MCP server must still verify the token and enforce principal binding independently.

!!! warning "API Management caching does not enforce MCP cacheScope"

    API Management [`cache-lookup` and `cache-store` policies](https://learn.microsoft.com/en-us/azure/api-management/cache-lookup-policy) cache HTTP GET requests only, whereas MCP calls use HTTP POST. No Microsoft documentation states that API Management reads `cacheScope` or `ttlMs`. Policies attached at MCP scope must not read `context.Response.Body` because [MCP responses are streamed](https://learn.microsoft.com/en-us/azure/api-management/monitor-mcp-servers) and reading the body breaks the stream. Do not rely on API Management to enforce `cacheScope`. Enforce `cacheScope: "private"` inside your MCP server for user-scoped cacheable results, and never cache MCP POST responses in a shared gateway cache without tenant and user identity in the key.

**Response inspection and context-injection filtering.** Use Azure AI Content Safety PII detection as a last-resort safety net to identify and redact PII, secrets, tokens, and internal identifiers before returning responses. Enable [[cap:prompt-shields-documents]] to filter instruction-like content from untrusted documents and tool outputs before persisting data into shared memory or retrieval indexes. Require explicit human approval before exporting, summarizing, or sharing context across agents, and show a preview of reused context.

**Data security posture with Microsoft Purview.** Use [[cap:purview-dspm]] to monitor data security posture across AI apps and agents. Microsoft renamed the earlier "DSPM for AI" experience to "DSPM for AI (classic)" when the current [Microsoft Purview Data Security Posture Management](https://learn.microsoft.com/en-us/purview/data-security-posture-management-learn-about) reached general availability in May 2026. For workloads using Microsoft Agent 365, [[cap:purview-agent-365]] provides default audit logging, sensitive-data classification, and Compliance Manager assessments when at least one licensed Agent 365 user exists in the tenant. No MCP-specific Purview control is documented, and [[cap:purview-mcp-dlp]] has no automatic coverage, so application-level isolation remains mandatory.

<!-- guide:diagram mcp10-solution -->

### Network security

For workloads with strict isolation or regulatory requirements, reinforce logical isolation at the network and compute layers:

- Deploy separate Azure Virtual Network instances per tenant when workload isolation policies require hard network boundaries.
- Configure Azure Private Link private endpoints per tenant for backend data stores such as Cosmos DB and Cache for Redis, and disable public network access.
- Evaluate Azure Dedicated Host for regulated environments that require physical host isolation.

## Implement

Use the following patterns to enforce tenant-bound state handles, correct `cacheScope` metadata, verified tenant-claim propagation, and hierarchical storage partitioning.

=== "Python"

    ```python
    import secrets
    from typing import Any

    DEFAULT_TTL_SECONDS = 1800  # 30 minutes


    def state_key(tenant_id: str, user_id: str, handle_id: str) -> str:
        """Build a tenant- and user-bound Redis key for an opaque state handle."""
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
        """Read state only when the verified token principal matches the key."""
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
          <audience>api://mcp-server-app-id</audience>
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

Emit structured telemetry for every state-handle creation, read, denial, and purge event to Azure Monitor Application Insights and Azure Monitor Log Analytics, and forward alerts to Microsoft Sentinel or Microsoft Defender XDR. Include `agent_id`, `context_id`, `tenant_id`, `user_oid`, `mcp_method`, and `cache_scope` in custom dimensions so security teams can detect boundary violations. See [[risk:MCP08]] for the full logging schema.

### Detection queries

The Kusto queries below assume your MCP server writes custom dimensions named `mcp_event`, `tenant_id`, `user_oid`, `handle_id`, `mcp_method`, and `cache_scope` to workspace-based Application Insights (`AppTraces`).

=== "State-handle boundary violations"

    ```kusto
    // Detect callers presenting a state handle that does not match their verified tenant or user.
    AppTraces
    | where TimeGenerated > ago(24h)
    | extend
        mcpEvent = tostring(Properties["mcp_event"]),
        tenantId = tostring(Properties["tenant_id"]),
        userOid = tostring(Properties["user_oid"]),
        handleId = tostring(Properties["handle_id"])
    | where mcpEvent == "state_handle_denied"
    | summarize
        DeniedCount = count(),
        DistinctHandles = dcount(handleId)
        by tenantId, userOid, bin(TimeGenerated, 15m)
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

1. **Contain the leak.** Disable affected MCP server replicas or revoke active state handles by flushing the affected tenant prefix in Cache for Redis (`{tenantId}:*`) and purging impacted Cosmos DB partitions.
2. **Invalidate shared caches.** Purge any intermediary cache entries for affected `resources/read` or list endpoints if a response emitted `cacheScope: "public"` in error.
3. **Scope the exposure.** Query Log Analytics for all `state_handle_read` and `resources/read` events tied to the affected `handle_id` or `tenant_id` across the incident window, and correlate with Defender XDR or Sentinel.
4. **Remediate and verify.** Fix the key-scoping, partition-key, or `cacheScope` defect, add negative cross-tenant tests to CI, and rotate any credentials or tokens that appeared in leaked context.

## Review checklist

Use these checks during architecture and code reviews. Control identifiers match the [MCP implementation security review](../tools/security-review-skill.md) skill.

- [ ] Authenticate and authorize every request independently, and never treat possession of a state handle as authentication (**MCP-01**, **MCP-02**).
- [ ] Generate opaque state handles with a CSPRNG and bind every lookup to the verified caller principal using a key pattern such as `{tenantId}:{userId}:{handleId}` (**MCP-02**).
- [ ] Return HTTP 405 on `GET` and `DELETE` requests to the MCP endpoint and ignore incoming legacy `Mcp-Session-Id` headers (**MCP-02**).
- [ ] Emit `ttlMs` and `cacheScope: "private"` on `resultType: "complete"` responses for all user-scoped or tenant-scoped results of `server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, and `resources/read` (**MCP-07**).
- [ ] Verify that `tools/call` responses and MRTR retries carrying `inputResponses` or `requestState` are never cached in shared intermediaries (**MCP-07**).
- [ ] Confirm that API Management policies do not read `context.Response.Body` at MCP scope and do not cache MCP POST responses without tenant and user identity in the key.
- [ ] Enforce hierarchical tenant partition keys in Cosmos DB and per-tenant namespaces in vector stores and retrieval indexes (**MCP10:2025**).
- [ ] Keep working contexts ephemeral with bounded TTLs (30 minutes default, 24 hours maximum) and automated purge jobs for expired contexts and embeddings (**MCP10:2025**).
- [ ] Filter untrusted tool outputs and documents with Prompt Shields before persisting context, and redact PII, secrets, tokens, and internal identifiers before returning responses (**MCP10:2025**).
- [ ] Require human approval before exporting, summarizing, or sharing context across agents, and log agent ID, context ID, read, write, and purge events to centralized monitoring (**MCP10:2025**).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->
