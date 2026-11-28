---
risk: MCP08
---

# MCP08: Lack of Audit and Telemetry

## Key takeaways

- Send MCP server, Azure API Management, Microsoft Entra ID, and virtual network flow logs to Azure Monitor Log Analytics. Match retention to incident response and compliance needs.
- Propagate W3C Trace Context and Baggage in `_meta` when present under Model Context Protocol (MCP) specification 2026-07-28. Do not correlate traces on `Mcp-Session-Id`.
- Log tool calls, resource reads, and Multi Round-Trip Requests (MRTR) with redacted parameters.
- Store logs in append-only write-once, read-many (WORM) Azure Storage with hashes, least-privilege role-based access control (RBAC), and locked time-based retention.
- Correlate MCP telemetry with Microsoft Sentinel, Microsoft Defender for Cloud AI threat protection, Microsoft Defender XDR, and virtual network flow logs.

## Real-world scenario

![Attacker exfiltrates customer data from an unmonitored MCP server for three weeks with no audit logs](../images/mcp08-scenario.webp)

!!! attack "Scenario: The invisible breach"

    With a compromised token, an attacker exfiltrates customer data from an unmonitored MCP server for three weeks before an external report exposes the breach.

    No logs show which tools ran, what data left, or which users the breach affected. The security team cannot measure scope, notify affected customers, or prove containment to regulators.

    <!-- guide:seen-in-production -->

## Understanding the risk

Without structured logs and traces, teams cannot detect active attacks, investigate incidents, prove compliance, or baseline tool use.

!!! spec "Changed in 2026-07-28"

    [MCP specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog) deprecates roots, sampling, and logging under SEP-2577 (a Specification Enhancement Proposal). Earliest removal is the first revision on or after 2027-07-28. MRTR (SEP-2322) replaces server-initiated requests and carries elicitation and, until their removal, deprecated roots and sampling. SEP-2567 removes protocol sessions (`Mcp-Session-Id`). The specification removes `logging/setLevel`, so log notifications apply only when `_meta` sets `io.modelcontextprotocol/logLevel`.

    Build audit trails from server telemetry, not MCP log notifications. See [What's new](../whats-new.md).

Log these signals per request:

- **Headers.** Log `MCP-Protocol-Version` and `Mcp-Method` on every request. Log `Mcp-Name` where [Streamable HTTP transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) requires it: `tools/call`, `resources/read`, `prompts/get`, plus `tasks/get`, `tasks/update`, `tasks/cancel` with the Tasks extension.
- **MRTR.** Log [MRTR](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr) `InputRequiredResult`, `inputResponses`, and `resultType` for elicitation and deprecated sampling.
- **Traces.** Propagate [`_meta`](https://modelcontextprotocol.io/specification/2026-07-28/basic#_meta) `traceparent`, `tracestate`, and `baggage` (SEP-414) in W3C Trace Context and Baggage formats when sent. Generate a server trace ID when absent, because these keys are optional.
- **Identity and schema.** Log the verified caller, client application ID (`azp` or `appid`) or agent ID, allow or deny decision, and scope or role. Record any application-level opaque state handle, target tool or resource, and active tool schema hash.

<!-- guide:diagram mcp08-attack -->

## The Azure solution

Correlate telemetry across identity, gateway, application, storage, and network layers.

| Control | Service | Status | Layer |
|---|---|---|---|
| Centralized log ingestion and Kusto correlation | [[svc:log-analytics]] | [[status:log-analytics-workspace]] | Application and identity |
| Distributed tracing with OpenTelemetry | [[svc:app-insights]] | [[status:app-insights-opentelemetry]] | Application |
| Dashboards and alert rules | [[svc:azure-monitor]] | [[status:azure-monitor-alerts]] | Operations |
| SIEM correlation and incident response | [[svc:sentinel]] | [[status:sentinel-siem]] | Security operations |
| AI threat protection and Defender XDR alerts | [[svc:defender-for-cloud]] and [[svc:defender-xdr]] | [[status:defender-ai-threat-protection]] | AI workload and XDR |
| Threat protection for Foundry AI agents | [[svc:defender-for-cloud]] | [[status:defender-foundry-agent-threat-protection]] | AI agent |
| Agent observability and governance | [[svc:agent-365]] | [[status:agent-365-commercial]] | Identity and governance |
| Tamper-evident append-only audit archive | [[svc:storage]] | [[status:storage-immutable-blobs]] | Storage |
| Virtual network flow logs and traffic analytics | [[svc:virtual-network]] | [[status:virtual-network-flow-logs]] | Network |

<!-- guide:diagram mcp08-solution -->

### Centralized logging and correlation

Log Analytics ingests diagnostic logs from MCP servers, API Management, Entra ID, and Azure network resources into one workspace. Enable diagnostic settings on every resource and correlate sign-in, gateway, tool, and data events with Kusto Query Language (KQL).

### MCP-aware application telemetry

Azure Monitor Application Insights with OpenTelemetry traces requests from gateway to tool execution and downstream calls. Never key traces on `Mcp-Session-Id`, which specification 2026-07-28 removed. Log `user_id`, client or agent ID, authorization decision, state handle, `mcp_name`, `resultType`, tool schema hash, and redacted parameters.

[[cap:agent-365-commercial]] emits `invoke_agent` and `execute_tool` spans and requires at least one licensed tenant user. Mask or tokenize personally identifiable information (PII) and apply data classification labels. Never log raw credentials, bearer tokens, or payloads with secrets.

In API Management, set the global (All APIs) frontend response payload bytes to log to `0`. At `0`, API Management neither buffers nor exposes streamed MCP responses.

### SIEM and Defender XDR correlation

Connect Log Analytics to Sentinel for security information and event management (SIEM) analytics rules, baselines, and playbooks. Pair Sentinel with [[cap:defender-ai-threat-protection]]. Its alerts flow to Defender XDR.

!!! warning "Defender AI threat protection scanning scope"

    AI threat protection scans only Azure OpenAI and Azure AI Model Inference text tokens, not MCP servers. For Microsoft Foundry agents, enable [[cap:defender-foundry-agent-threat-protection]] and keep server OpenTelemetry logs active.

### Visibility dashboards and alerting

Build Azure Monitor Workbooks for tool usage, authentication failures, MRTR round-trips, and errors. Set scheduled query alerts for off-hours calls, repeated authorization failures, unverified callers, `-32020` header mismatches, and data access spikes.

### Tamper-evident log storage and verification

Export Log Analytics tables to append-only WORM Azure Storage with time-based immutability. Compute HMAC or SHA-256 hashes over each exported batch. Enforce least-privilege RBAC on log access and retention, and lock the time-based policy against deletion. Apply dual authorization for deletion as an OWASP MCP08 process control. Match compliance retention such as the 1-year PCI DSS minimum, and run periodic audit drills and tamper tests.

### Network security

Network telemetry is a second signal when attackers disable or evade application logs. On MCP subnets, enable virtual network flow logs and traffic analytics in Azure Network Watcher. They capture outbound connections, lateral movement, and unexpected destinations. Correlate flows with Application Insights and Entra ID sign-in logs to confirm exfiltration. Where supported, send diagnostic and telemetry exports over Azure Private Link private endpoints so audit data stays off the public internet.

## Implement

Instrument your MCP server with OpenTelemetry and deploy immutable storage.

=== "Python"

    For a new Python MCP server, install `microsoft-opentelemetry` (the Microsoft OpenTelemetry Distro) and set `APPLICATIONINSIGHTS_CONNECTION_STRING`. Load `AUDIT_HMAC_KEY` from Azure Key Vault into the environment so the key stays outside the log store. `use_microsoft_opentelemetry(enable_azure_monitor=True, logger_name="contoso.mcp.audit")` attaches Azure Monitor to that logger only and excludes SDK logs. Call `logger.setLevel(logging.INFO)` so `INFO` records reach `AppTraces.Properties`.

    HMAC-SHA256 signatures with an external key detect edits. Batch digests in immutable storage detect deletion or truncation. The HMAC signs every string field in `record` except `hmac_sha256`, with `arguments_redacted` capped at 8,192 characters for Application Insights. To verify from `AppTraces.Properties`, recompute the HMAC over only `record` keys without `hmac_sha256` and ignore exporter keys like `logger_name`.

    ```python
    import hashlib
    import hmac
    import json
    import logging
    import os
    from typing import Any

    from microsoft.opentelemetry import use_microsoft_opentelemetry
    from opentelemetry import trace
    from opentelemetry.propagate import extract

    AUDIT_LOGGER_NAME = "contoso.mcp.audit"
    use_microsoft_opentelemetry(
        enable_azure_monitor=True,
        logger_name=AUDIT_LOGGER_NAME,
    )
    tracer = trace.get_tracer("contoso.mcp.server")
    logger = logging.getLogger(AUDIT_LOGGER_NAME)
    logger.setLevel(logging.INFO)
    REDACTED_KEYS = {"token", "password", "secret", "authorization", "api_key"}
    MAX_PROPERTY_CHARS = 8192


    def redact_params(params: dict[str, Any]) -> dict[str, Any]:
        return {
            key: "[REDACTED]" if key.lower() in REDACTED_KEYS else value
            for key, value in params.items()
        }


    def compute_audit_hmac(record: dict[str, str], key: bytes) -> str:
        canonical = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hmac.new(key, canonical, hashlib.sha256).hexdigest()


    def log_mcp_request(
        *,
        method: str,
        name: str | None,
        result_type: str,
        user_id: str,
        client_id: str,
        client_ip: str,
        authz_decision: str,
        authz_scope: str,
        http_status: int = 200,
        jsonrpc_error_code: int | None = None,
        state_handle: str | None,
        mrtr_request_id: str | None,
        schema_hash: str,
        arguments: dict[str, Any],
        meta: dict[str, Any] | None = None,
        has_input_responses: bool = False,
        hmac_key: bytes | None = None,
    ) -> dict[str, str]:
        # Extract W3C Trace Context and Baggage from _meta when present (SEP-414).
        carrier = {
            k: str(v)
            for k, v in (meta or {}).items()
            if k in {"traceparent", "tracestate", "baggage"} and v is not None
        }
        parent_ctx = extract(carrier=carrier) if carrier else None

        safe_args = redact_params(arguments)
        redacted_json = json.dumps(safe_args, sort_keys=True)
        if len(redacted_json) > MAX_PROPERTY_CHARS:
            redacted_json = redacted_json[: MAX_PROPERTY_CHARS - 12] + "...truncated"

        with tracer.start_as_current_span(f"contoso.mcp.{method}", context=parent_ctx) as span:
            span.set_attribute("contoso.mcp.method", method)
            if name:
                span.set_attribute("contoso.mcp.name", name)
            span.set_attribute("contoso.mcp.result_type", result_type)
            span.set_attribute("contoso.mcp.user_id", user_id)
            span.set_attribute("contoso.mcp.client_id", client_id)
            span.set_attribute("contoso.mcp.client_ip", client_ip)
            span.set_attribute("contoso.mcp.authz_decision", authz_decision)
            span.set_attribute("contoso.mcp.http_status", http_status)
            if jsonrpc_error_code is not None:
                span.set_attribute("contoso.mcp.jsonrpc_error_code", jsonrpc_error_code)
            span.set_attribute("contoso.mcp.schema_hash", schema_hash)
            span.set_attribute("contoso.mcp.has_input_responses", has_input_responses)
            if state_handle:
                span.set_attribute("contoso.mcp.state_handle", state_handle)
            if mrtr_request_id:
                span.set_attribute("contoso.mcp.mrtr_request_id", mrtr_request_id)

            record: dict[str, str] = {
                "mcp_method": method,
                "mcp_name": name or "",
                "result_type": result_type,
                "user_id": user_id,
                "client_id": client_id,
                "client_ip": client_ip,
                "authz_decision": authz_decision,
                "authz_scope": authz_scope,
                "http_status": str(http_status),
                "jsonrpc_error_code": "" if jsonrpc_error_code is None else str(jsonrpc_error_code),
                "state_handle": state_handle or "",
                "mrtr_request_id": mrtr_request_id or "",
                "schema_hash": schema_hash,
                "has_input_responses": "true" if has_input_responses else "false",
                "arguments_redacted": redacted_json,
            }
            signing_key = hmac_key or os.environ["AUDIT_HMAC_KEY"].encode("utf-8")
            record["hmac_sha256"] = compute_audit_hmac(record, signing_key)
            logger.info("mcp_request", extra=record)
            return record
    ```

=== "Bicep"

    Deploy at resource-group scope with a globally unique `storageAccountName`. You cannot disable version-level immutability once you enable it. The template starts the account policy `Unlocked` so you can test export. Exported `am-*` containers inherit it. Lock the policy after verification. Locks are permanent.

    ```bicep
    param location string = resourceGroup().location
    param workspaceName string = 'law-mcp-audit'
    param appInsightsName string = 'appi-mcp-server'
    param storageAccountName string
    param retentionInDays int = 365

    resource logAnalytics 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
      name: workspaceName
      location: location
      properties: {
        sku: {
          name: 'PerGB2018'
        }
        retentionInDays: retentionInDays
      }
    }

    resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
      name: appInsightsName
      location: location
      kind: 'web'
      properties: {
        Application_Type: 'web'
        WorkspaceResourceId: logAnalytics.id
      }
    }

    resource auditStorage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
      name: storageAccountName
      location: location
      sku: {
        name: 'Standard_GRS'
      }
      kind: 'StorageV2'
      properties: {
        allowBlobPublicAccess: false
        minimumTlsVersion: 'TLS1_2'
        supportsHttpsTrafficOnly: true
        immutableStorageWithVersioning: {
          enabled: true
          immutabilityPolicy: {
            immutabilityPeriodSinceCreationInDays: retentionInDays
            state: 'Unlocked'
            allowProtectedAppendWrites: true
          }
        }
      }
    }

    resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
      parent: auditStorage
      name: 'default'
      properties: {
        isVersioningEnabled: true
      }
    }

    // Export audit tables to Storage. Log Analytics writes one am-<table> container per table,
    // and each container inherits the account-level immutability policy above.
    resource auditDataExport 'Microsoft.OperationalInsights/workspaces/dataExports@2023-09-01' = {
      parent: logAnalytics
      name: 'mcp-audit-export'
      properties: {
        destination: {
          resourceId: auditStorage.id
        }
        tableNames: [
          'AppTraces'
          'ApiManagementGatewayLogs'
          'SigninLogs'
        ]
        enable: true
      }
    }

    // Optional container for application-written batch HMAC digests.
    resource auditDigestContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
      parent: blobService
      name: 'mcp-audit-digests'
      properties: {
        publicAccess: 'None'
        immutableStorageWithVersioning: {
          enabled: true
        }
      }
    }
    ```

## Detect and respond

Run these Kusto queries in Log Analytics or workspace-based Application Insights. Comments list the expected custom dimensions.

=== "Tool calls by tool name"

    ```kusto
    // Assumes workspace-based Application Insights table AppTraces with custom dimensions:
    // mcp_method, mcp_name, user_id, result_type, schema_hash
    AppTraces
    | where TimeGenerated > ago(24h)
    | extend
        McpMethod = tostring(Properties.mcp_method),
        ToolName = tostring(Properties.mcp_name),
        UserId = tostring(Properties.user_id),
        ResultType = tostring(Properties.result_type),
        SchemaHash = tostring(Properties.schema_hash)
    | where McpMethod == "tools/call"
    | summarize
        CallCount = count(),
        DistinctUsers = dcount(UserId),
        DistinctSchemas = dcount(SchemaHash),
        InputRequiredCount = countif(ResultType == "input_required")
        by ToolName
    | order by CallCount desc
    ```

=== "Authorization failures"

    ```kusto
    // Assumes workspace-based Application Insights table AppTraces with custom dimensions:
    // mcp_method, mcp_name, user_id, http_status, jsonrpc_error_code, client_ip
    AppTraces
    | where TimeGenerated > ago(24h)
    | extend
        McpMethod = tostring(Properties.mcp_method),
        TargetName = tostring(Properties.mcp_name),
        UserId = tostring(Properties.user_id),
        HttpStatus = toint(Properties.http_status),
        JsonRpcError = toint(Properties.jsonrpc_error_code),
        ClientIp = tostring(Properties.client_ip)
    | where HttpStatus in (401, 403) or JsonRpcError == -32020
    | summarize
        FailureCount = count(),
        Methods = make_set(McpMethod, 10),
        Targets = make_set(TargetName, 10)
        by bin(TimeGenerated, 15m), UserId, ClientIp, HttpStatus, JsonRpcError
    | where FailureCount >= 5
    | order by TimeGenerated desc, FailureCount desc
    ```

=== "Multi Round-Trip Requests"

    ```kusto
    // Assumes workspace-based Application Insights table AppTraces with custom dimensions:
    // mcp_method, mcp_name, user_id, result_type, has_input_responses, mrtr_request_id
    // (the server-embedded identifier carried inside requestState across retries).
    AppTraces
    | where TimeGenerated > ago(24h)
    | extend
        McpMethod = tostring(Properties.mcp_method),
        TargetName = tostring(Properties.mcp_name),
        UserId = tostring(Properties.user_id),
        ResultType = tostring(Properties.result_type),
        HasInputResponses = tobool(Properties.has_input_responses),
        MrtrRequestId = tostring(Properties.mrtr_request_id)
    | where ResultType == "input_required" or HasInputResponses == true
    | summarize
        RoundTrips = count(),
        InputRequiredEvents = countif(ResultType == "input_required"),
        RetryEvents = countif(HasInputResponses == true),
        FirstSeen = min(TimeGenerated),
        LastSeen = max(TimeGenerated)
        by MrtrRequestId, UserId, McpMethod, TargetName
    | order by RoundTrips desc
    ```

=== "Anomaly baseline"

    ```kusto
    // Assumes workspace-based Application Insights table AppTraces with custom dimensions:
    // mcp_method, mcp_name
    let lookback = 14d;
    let step = 1h;
    AppTraces
    | where TimeGenerated > ago(lookback)
    | extend
        McpMethod = tostring(Properties.mcp_method),
        ToolName = tostring(Properties.mcp_name)
    | where McpMethod == "tools/call" and isnotempty(ToolName)
    | make-series CallCount = count() default=0 on TimeGenerated from ago(lookback) to now() step step by ToolName
    | extend (Anomalies, Score, Baseline) = series_decompose_anomalies(CallCount, 2.5, -1, 'linefit')
    | mv-expand TimeGenerated to typeof(datetime), CallCount to typeof(long), Anomalies to typeof(double), Score to typeof(double), Baseline to typeof(double)
    | where Anomalies > 0 and TimeGenerated > ago(24h)
    | project TimeGenerated, ToolName, CallCount, Baseline = round(Baseline, 1), Score = round(Score, 2)
    | order by Score desc
    ```

Follow these steps when an alert fires:

1. Join Application Insights tables on `OperationId`. Correlate API Management and Entra ID sign-in logs by caller, client IP, and time window. List every tool call, resource read, and state handle tied to the caller.
2. Revoke the user's refresh tokens and sessions, or disable the user, service principal, or agent identity in Entra ID. Assume a replayed access token still works at your MCP server until it expires, 60 to 90 minutes by default.
3. Recompute HMAC or SHA-256 hashes against Azure Storage WORM to verify log integrity.
4. Check virtual network flow logs and traffic analytics in the incident window for egress outside the private network.
5. Update alert thresholds, redaction filters, and retention checks in a post-incident drill.

## Review checklist

Checks match the [MCP implementation security review skill](../tools/security-review-skill.md):

- [ ] **MCP08:2025.** Write structured logs for every tool call, resource read, and prompt fetch. Record the caller, client or agent ID, authorization decision, target name, `resultType`, and timestamp.
- [ ] **MCP08:2025.** Propagate `_meta` `traceparent`, `tracestate`, and `baggage` when sent. Do not key traces on `Mcp-Session-Id`, which specification 2026-07-28 removed.
- [ ] **MCP-02, MCP-06, MCP-10.** Bind state handles to verified callers and log `-32020` header mismatches. With the Tasks extension active, log `Mcp-Name` for `tasks/get`, `tasks/update`, and `tasks/cancel`.
- [ ] **MCP-09.** Log MRTR `InputRequiredResult` and `inputResponses` without secrets. Confirm no form-mode elicitation requests credentials.
- [ ] **MCP08:2025.** Redact secrets, bearer tokens, and PII on the server. Set API Management global (All APIs) frontend response payload bytes to log to `0`.
- [ ] **MCP08:2025.** Forward MCP server, gateway, identity, and virtual network flow logs to Log Analytics and Sentinel, with Defender XDR alert correlation enabled.
- [ ] **MCP08:2025.** Export logs to append-only WORM Azure Storage, verify HMAC or SHA-256 hashes, and enforce least-privilege RBAC and locked time-based retention.
- [ ] **MCP08:2025.** Keep baselines, compliance retention, and periodic tamper drills. Alert on off-hours spikes, authorization failures, and anonymous calls.

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->

