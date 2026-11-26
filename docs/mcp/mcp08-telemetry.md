---
risk: MCP08
---

# MCP08: Lack of Audit and Telemetry

## Key takeaways

- Centralize logs from MCP servers, Azure API Management, Microsoft Entra ID, and virtual network flow logs in Azure Monitor Log Analytics. Match log retention to your incident response and compliance requirements.
- Propagate W3C Trace Context (`traceparent`, `tracestate`) and W3C Baggage (`baggage`) through `_meta` when present under Model Context Protocol (MCP) specification 2026-07-28. Do not correlate traces with `Mcp-Session-Id`, which that specification removed.
- Log tool calls, resource reads, Multi Round-Trip Requests (MRTR) `InputRequiredResult` and `inputResponses` round-trips, `resultType`, `Mcp-Method`, and `Mcp-Name` where required, with redacted parameters.
- Store audit trails in append-only Azure Storage with write-once, read-many (WORM) immutability and HMAC or SHA-256 integrity checks. Protect them with least-privilege role-based access control (RBAC) and a locked time-based retention policy.
- Correlate MCP telemetry across Microsoft Sentinel analytics rules, Microsoft Defender for Cloud AI threat protection, Microsoft Defender XDR alerts, and virtual network flow logs.

## Real-world scenario

![Illustration of an attacker stealing customer data from an unmonitored MCP server over three weeks with no audit logs](../images/mcp08-scenario.webp)

!!! attack "Scenario: The invisible breach"

    An attacker uses a compromised token to call tools on an unmonitored MCP server and exfiltrates customer data for three weeks. When an external report exposes the breach, the security team cannot reconstruct what happened.

    No logs record which tools ran, what data left the system, or which users were affected. The team cannot measure the scope of the breach, notify the affected customers, or prove containment to regulators.

    <!-- guide:seen-in-production -->

## Understanding the risk

Without structured audit logs and distributed traces, you cannot see what happens on an MCP server. Security teams cannot detect active attacks, investigate incidents after disclosure, prove compliance to auditors, or baseline normal tool use.

!!! spec "Changed in 2026-07-28"

    [MCP specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog) deprecates sampling and logging under SEP-2577 (a Specification Enhancement Proposal), with earliest removal in the first revision released on or after 2027-07-28. MRTR (SEP-2322) replaces server-initiated requests and carries elicitation as well as deprecated sampling until sampling is removed. SEP-2567 removes protocol-level sessions (`Mcp-Session-Id`). The specification also removes `logging/setLevel`, so server log notifications apply only to requests that set `io.modelcontextprotocol/logLevel` in `_meta`. Build audit trails from server-side telemetry, not from MCP log notifications. See [What's new](../whats-new.md) for the full list of specification changes.

Record every signal needed to reconstruct who called what, when, and with what outcome:

- **Method and target headers.** Log `MCP-Protocol-Version` and `Mcp-Method` on every request. Log `Mcp-Name` where [Streamable HTTP transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) requires it: `tools/call`, `resources/read`, and `prompts/get`, plus `tasks/get`, `tasks/update`, and `tasks/cancel` when the Tasks extension is active.
- **Multi Round-Trip Request flows.** Log [MRTR](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr) `InputRequiredResult` responses, `inputResponses` retries, and `resultType` values so reviewers can trace multi-step elicitation and deprecated sampling requests.
- **Distributed trace context.** Propagate the reserved [`_meta` keys](https://modelcontextprotocol.io/specification/2026-07-28/basic#_meta) `traceparent`, `tracestate`, and `baggage` (SEP-414) in W3C Trace Context and W3C Baggage formats when MCP clients send them. Because sending these keys is optional, generate a server trace ID when they are absent.
- **Identity and schema context.** Log the verified caller identity, the calling client application ID (`azp` or `appid`) or agent identity, the authorization allow or deny decision, and the scope or role behind it. Also record any application-level opaque state handle, the invoked tool or resource name, and the active tool schema hash so you can tie each call to a specific tool definition.

<!-- guide:diagram mcp08-attack -->

## The Azure solution

Correlate structured telemetry across identity, gateway, application, storage, and network layers.

| Control | Service | Status | Layer |
|---|---|---|---|
| Centralized log ingestion and Kusto correlation | [[svc:log-analytics]] | [[status:log-analytics-workspace]] | Application and identity |
| Distributed tracing with OpenTelemetry | [[svc:app-insights]] | [[status:app-insights-opentelemetry]] | Application |
| Investigation dashboards and alert rules | [[svc:azure-monitor]] | [[status:azure-monitor-alerts]] | Operations |
| Security information and event management (SIEM) correlation and incident response | [[svc:sentinel]] | [[status:sentinel-siem]] | Security operations |
| AI threat protection with Defender XDR alert correlation | [[svc:defender-for-cloud]] and [[svc:defender-xdr]] | [[status:defender-ai-threat-protection]] | AI workload and XDR |
| Threat protection for Foundry AI agents | [[svc:defender-for-cloud]] | [[status:defender-foundry-agent-threat-protection]] | AI agent |
| Agent observability and governance | [[svc:agent-365]] | [[status:agent-365-commercial]] | Identity and governance |
| Tamper-evident append-only audit archive | [[svc:storage]] | [[status:storage-immutable-blobs]] | Storage |
| Network flow logs and Traffic Analytics | [[svc:virtual-network]] | [[status:virtual-network-flow-logs]] | Network |

<!-- guide:diagram mcp08-solution -->

### Centralized logging and correlation

Log Analytics ingests diagnostic logs from MCP servers, API Management, Entra ID, and Azure network resources into one workspace. Enable diagnostic settings on every Azure resource so logs forward automatically. Run Kusto Query Language (KQL) queries to correlate sign-in events, gateway decisions, tool calls, and data access across each request.

### MCP-aware application telemetry

Azure Monitor Application Insights with OpenTelemetry traces each request from gateway entry through tool execution and downstream calls. Because MCP specification 2026-07-28 has no protocol sessions, do not key traces on `Mcp-Session-Id`. Record `user_id`, the client application or agent ID, the authorization decision, any application-level state handle, `mcp_name`, `resultType`, the tool schema hash, and redacted parameter summaries. [[cap:agent-365-commercial]] emits agent activity as OpenTelemetry spans such as `invoke_agent` and `execute_tool`, and requires at least one licensed user in the tenant. Mask or tokenize personally identifiable information (PII), apply data classification labels, and never write raw credentials, bearer tokens, or secret-bearing payloads to telemetry. In API Management diagnostics, set the frontend response payload bytes to log to `0` at the global (All APIs) diagnostic scope so API Management does not buffer or expose streamed MCP responses.

### SIEM and Defender XDR correlation

Connect your Log Analytics workspace to Sentinel for cross-layer analytics rules, behavioral baselines, and incident playbooks. Pair Sentinel with [[cap:defender-ai-threat-protection]]. Its alerts appear in the Defender XDR portal for correlation.

!!! warning "Defender AI threat protection scanning scope"

    Defender for Cloud AI threat protection scans text tokens only on Azure OpenAI and Azure AI Model Inference endpoints. It does not scan MCP servers directly. For Microsoft Foundry agents, also enable [[cap:defender-foundry-agent-threat-protection]] and keep server-side OpenTelemetry logging active.

### Visibility dashboards and alerting

Build Azure Monitor Workbooks to track tool usage patterns, authentication failures, MRTR round-trip counts, and error rates. Configure scheduled query alerts for off-hours tool execution, repeated authorization failures, tool calls with no verified caller, header-mismatch rejections (`-32020`), and spikes in data access.

### Tamper-evident log storage and verification

Export Log Analytics tables to append-only Azure Storage containers with time-based WORM immutability policies to prevent modification. Compute HMAC or SHA-256 hashes over exported audit batches so investigators can verify log integrity. Restrict log access and retention changes with least-privilege RBAC, and lock the time-based retention policy to block deletion in Azure. Apply dual authorization for deletion as a process control under OWASP MCP08. Align retention with compliance frameworks such as the 1-year PCI DSS minimum, and run periodic audit drills and tamper tests to verify the audit trail.

### Network security

Network telemetry provides a corroborating signal when an attacker disables or evades application logging. Enable virtual network flow logs and Traffic Analytics to capture outbound connections, lateral movement, and unexpected destinations from MCP server subnets. Correlate network flow records with Application Insights traces and Entra ID sign-in logs to confirm exfiltration paths. Route diagnostic and telemetry export traffic over Azure Private Link private endpoints where supported so audit data stays off the public internet.

## Implement

Instrument your MCP server with OpenTelemetry for structured, redacted telemetry and deploy centralized, immutable audit storage in Azure.

=== "Python"

    For a new Python MCP server, install `microsoft-opentelemetry` (the Microsoft OpenTelemetry Distro) and set `APPLICATIONINSIGHTS_CONNECTION_STRING` in your environment. Load the HMAC key from Azure Key Vault into the `AUDIT_HMAC_KEY` environment variable so the key stays outside the log store. `use_microsoft_opentelemetry(enable_azure_monitor=True, logger_name="contoso.mcp.audit")` attaches the Azure Monitor log handler to that logger without collecting SDK logs. Call `logger.setLevel(logging.INFO)` so `INFO` audit records reach `AppTraces.Properties`.

    Signing each record with an external HMAC-SHA256 key detects record modification, and writing batch digests to the immutable storage container detects deletion or truncation. The HMAC covers every string field in `record` except `hmac_sha256`, with `arguments_redacted` capped at 8,192 characters to match the Application Insights property limit. To verify a record from `AppTraces.Properties`, recompute the digest over only the keys in `record`, without `hmac_sha256`. `AppTraces.Properties` also holds keys that the exporter adds, such as `logger_name`.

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

    Deploy this template at resource-group scope with a globally unique `storageAccountName`. Version-level immutability on a storage account is permanent and cannot be disabled. This template creates the account-level immutability policy in the `Unlocked` state so you can test Log Analytics data export, and exported `am-*` containers inherit that policy. After you verify export, lock the policy. Locking is irreversible.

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

Run these Kusto queries in a workspace-based Application Insights or Log Analytics workspace to monitor tool usage, authorization failures, MRTR flows, and volume anomalies. Each query lists its expected custom dimension names in comments.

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

When an alert fires, follow these response steps:

1. Join Application Insights tables on `OperationId`. Correlate API Management gateway logs and Entra ID sign-in logs by caller identity, client IP address, and time window to list every tool call, resource read, and state handle tied to the caller.
2. Revoke the user's refresh tokens and sessions, or disable the affected user, service principal, or agent identity in Entra ID. Issued access tokens remain valid until they expire, 60 to 90 minutes by default, so assume a replayed token still works at your MCP server until expiration.
3. Recompute HMAC or SHA-256 digests against the immutable Azure Storage WORM archive to verify audit log integrity.
4. Inspect virtual network flow logs and Traffic Analytics for the incident window to determine whether data left the private network.
5. Update alert thresholds, redaction filters, and retention checks during a post-incident audit drill.

## Review checklist

These checks mirror the telemetry and logging controls in the [MCP implementation security review skill](../tools/security-review-skill.md):

- [ ] **MCP08:2025.** Emit structured logs for every tool call, resource read, and prompt fetch with caller identity, client or agent ID, authorization decision, tool or resource name, `resultType`, and timestamp.
- [ ] **MCP08:2025.** Propagate W3C Trace Context (`traceparent`, `tracestate`) and W3C Baggage (`baggage`) from `_meta` when present instead of the `Mcp-Session-Id` header, which MCP specification 2026-07-28 removed.
- [ ] **MCP-02, MCP-06, MCP-10.** Bind opaque state handles to the verified caller principal, log header-body mismatch rejections (`-32020`), and log `Mcp-Name` task IDs for `tasks/get`, `tasks/update`, and `tasks/cancel` when the Tasks extension is enabled.
- [ ] **MCP-09.** Log MRTR `InputRequiredResult` and `inputResponses` round-trips without recording secrets, and confirm that no form-mode elicitation requests a credential.
- [ ] **MCP08:2025.** Redact or mask secrets, bearer tokens, and PII before logs leave the MCP server, and set the frontend response payload bytes to log to `0` at the global (All APIs) diagnostic scope in API Management.
- [ ] **MCP08:2025.** Forward MCP server, gateway, identity, and virtual network flow logs to a centralized Log Analytics workspace and Sentinel, with Defender XDR alert correlation enabled.
- [ ] **MCP08:2025.** Export audit logs to append-only Azure Storage with WORM immutability, verify integrity with HMAC or SHA-256 hashing, and enforce least-privilege RBAC with a locked time-based retention policy.
- [ ] **MCP08:2025.** Maintain behavioral baselines, compliance-aligned retention, and periodic tamper-detection drills. Configure alert rules for off-hours spikes, authorization failures, and anonymous tool calls.

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->

