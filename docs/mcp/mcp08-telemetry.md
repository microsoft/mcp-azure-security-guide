---
risk: MCP08
---

# MCP08: Lack of Audit and Telemetry

## Key takeaways

- Centralize logs from MCP servers, Azure API Management, Microsoft Entra ID, and network flow telemetry in Azure Monitor Log Analytics with retention aligned to incident response and compliance requirements.
- Propagate W3C Trace Context (`traceparent`, `tracestate`) and W3C Baggage (`baggage`) through `_meta` when present under Model Context Protocol (MCP) specification 2026-07-28 instead of relying on removed protocol `session_id` fields.
- Log tool invocations, resource reads, Multi Round-Trip Requests (MRTR) `InputRequiredResult` and `inputResponses` round-trips, `resultType`, `Mcp-Method`, and required `Mcp-Name` headers with redacted parameters.
- Store audit trails in append-only Azure Storage with write-once, read-many (WORM) immutability policies and cryptographic integrity checks using HMAC or SHA-256, protected by least-privilege RBAC and dual authorization for deletion.
- Correlate MCP telemetry across Microsoft Sentinel analytics rules, Microsoft Defender for Cloud AI threat protection, Microsoft Defender XDR alerts, and network flow logs.

## Real-world scenario

![Illustration of an attacker exfiltrating customer data from an unmonitored MCP server over three weeks without leaving audit logs](../images/mcp08-scenario.webp)

!!! attack "Scenario: The invisible breach"

    An attacker compromises an MCP server and spends three weeks quietly exfiltrating customer data. When an external report finally exposes the breach, the security team cannot reconstruct what happened.

    No logs record which tools ran, what data left the system, or which users were affected. The team cannot scope the breach, notify the affected customers, or prove containment to regulators.

    <!-- guide:seen-in-production -->

## Understanding the risk

Without structured audit logs and distributed traces, security teams have no visibility into MCP server activity. Teams cannot detect active attacks, investigate incidents after disclosure, demonstrate compliance to auditors, or establish behavioral baselines for normal tool use.

!!! spec "Changed in 2026-07-28"

    In [MCP specification 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog), sampling is deprecated under Specification Enhancement Proposal (SEP) SEP-2577, and Multi Round-Trip Requests (MRTR) replace server-initiated requests under SEP-2322. Protocol-level sessions (`Mcp-Session-Id`) are removed under SEP-2567, and `logging/setLevel` is removed so server log notifications only apply to requests that set `io.modelcontextprotocol/logLevel` in `_meta`. See [What's new](../whats-new.md) for the full list of specification changes.

Record every signal needed to reconstruct who called what, when, and with what outcome:

- **Method and target headers.** Log the `Mcp-Method` header on every request, and log the `Mcp-Name` header where [Streamable HTTP transport](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) requires it: `tools/call`, `resources/read`, and `prompts/get` requests, plus `tasks/get`, `tasks/update`, and `tasks/cancel` requests when the Tasks extension is active.
- **Multi Round-Trip Request flows.** Log [MRTR](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr) `InputRequiredResult` responses, `inputResponses` retries, and `resultType` values so reviewers can trace multi-step elicitation or legacy sampling flows.
- **Distributed trace context.** Propagate the reserved [`_meta` keys](https://modelcontextprotocol.io/specification/2026-07-28/basic#meta) `traceparent`, `tracestate`, and `baggage` (SEP-414) when clients include them, following W3C Trace Context and W3C Baggage formats. Sending these keys is optional for clients, so generate a server trace ID when they are absent.
- **Identity and schema context.** Log the verified caller identity, any application-level opaque state handle, the invoked tool or resource name, and the active tool schema hash so you can tie each call back to a specific tool definition.

<!-- guide:diagram mcp08-attack -->

## The Azure solution

Correlate structured telemetry across identity, gateway, application, storage, and network layers to maintain full visibility over MCP deployments.

| Control | Service | Status | Layer |
|---|---|---|---|
| Centralized log ingestion and Kusto correlation | [[svc:log-analytics]] | Core Azure service | Application and identity |
| Distributed tracing with OpenTelemetry | [[svc:app-insights]] | Core Azure service | Application |
| Investigation dashboards and alert rules | [[svc:azure-monitor]] | Core Azure service | Operations |
| SIEM correlation and incident response | [[svc:sentinel]] | Core Azure service | Security operations |
| AI threat protection with Defender XDR alert correlation | [[svc:defender-for-cloud]] and [[svc:defender-xdr]] | [[status:defender-ai-threat-protection]] | AI workload and XDR |
| Threat protection for Foundry AI agents | [[svc:defender-for-cloud]] | [[status:defender-foundry-agent-threat-protection]] | AI agent |
| Agent observability and governance | [[svc:agent-365]] | [[status:agent-365-commercial]] | Identity and governance |
| Tamper-evident append-only audit archive | [[svc:storage]] | Core Azure service | Storage |
| Network flow logs and Traffic Analytics | [[svc:virtual-network]] | Core Azure service | Network |

**Centralized logging and correlation.** Azure Monitor Log Analytics ingests diagnostic logs from MCP servers, Azure API Management, Microsoft Entra ID, and Azure network resources into one workspace. Enable diagnostic settings on every Azure resource so logs forward automatically, and run Kusto Query Language (KQL) queries to correlate sign-in events, gateway decisions, tool invocations, and data access across the request lifecycle.

**MCP-aware application telemetry.** Azure Monitor Application Insights with OpenTelemetry traces a request from gateway entry through tool execution and downstream calls. Because MCP specification 2026-07-28 removes protocol-level sessions, do not log or key traces on a protocol `session_id` field. Record `user_id`, any application-level opaque state handle, `tool_name`, `resultType`, the tool schema hash, and redacted parameter summaries. Mask or tokenize PII, apply data classification labels, and never write raw credentials, bearer tokens, or secret-bearing payloads to telemetry. In API Management diagnostics, set frontend response payload bytes to log to `0` at global scope so streamed MCP responses are not buffered or exposed.

**SIEM and Defender XDR correlation.** Connect your Log Analytics workspace to Microsoft Sentinel for cross-layer analytics rules, behavioral baselines, and incident playbooks. Pair Sentinel with [[cap:defender-ai-threat-protection]] Alerts from that service correlate in Microsoft Defender XDR across cloud and endpoint signals.

!!! warning "Defender AI threat protection scanning scope"

    Microsoft Defender for Cloud AI threat protection scans text tokens only on Azure OpenAI and Azure AI Model Inference endpoints and does not scan MCP servers directly. For Microsoft Foundry agents, also enable [[cap:defender-foundry-agent-threat-protection]] and keep server-side OpenTelemetry logging active.

**Visibility dashboards and alerting.** Build Azure Monitor Workbooks to track tool usage patterns, authentication failures, MRTR round-trip counts, and error rates. Configure scheduled query alerts for off-hours tool execution, repeated authorization failures, header-mismatch rejections (`-32020`), and spikes in data access.

**Tamper-evident log storage and verification.** Protect audit records from modification by exporting Log Analytics tables to append-only Azure Storage containers configured with time-based immutability policies (WORM). Compute cryptographic hashes using HMAC or SHA-256 on exported audit batches so investigators can verify log integrity. Restrict log access and retention changes with least-privilege RBAC, require dual authorization for deletion, align retention with compliance frameworks such as the one-year PCI DSS minimum, and run periodic audit drills and tamper tests to verify the audit trail.

<!-- guide:diagram mcp08-solution -->

### Network security

Network telemetry provides a corroborating signal when an attacker disables or evades application logging. Enable virtual network flow logs (or network security group flow logs) and Traffic Analytics to capture outbound connections, lateral movement, and unexpected destinations from MCP server subnets. Correlate network flow records with Application Insights traces and Entra ID sign-in logs to confirm exfiltration paths. Route diagnostic and telemetry export traffic over Azure Private Link private endpoints where supported so audit data stays off the public internet.

## Implement

Instrument your MCP server with OpenTelemetry for structured, redacted telemetry and deploy centralized, immutable audit storage in Azure.

=== "Python"

    ```python
    import hashlib
    import json
    from typing import Any

    from opentelemetry import trace
    from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator

    tracer = trace.get_tracer("contoso.mcp.server")
    propagator = TraceContextTextMapPropagator()
    REDACTED_KEYS = {"token", "password", "secret", "authorization", "api_key"}


    def redact_params(params: dict[str, Any]) -> dict[str, Any]:
        return {
            key: "[REDACTED]" if key.lower() in REDACTED_KEYS else value
            for key, value in params.items()
        }


    def compute_audit_digest(record: dict[str, Any]) -> str:
        canonical = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()


    def log_mcp_request(
        *,
        method: str,
        name: str | None,
        result_type: str,
        user_id: str,
        state_handle: str | None,
        schema_hash: str,
        arguments: dict[str, Any],
        meta: dict[str, Any] | None = None,
        has_input_responses: bool = False,
    ) -> dict[str, Any]:
        # Extract W3C Trace Context from _meta when present (SEP-414).
        carrier = {
            k: str(v)
            for k, v in (meta or {}).items()
            if k in {"traceparent", "tracestate", "baggage"} and v is not None
        }
        parent_ctx = propagator.extract(carrier=carrier) if "traceparent" in carrier else None

        safe_args = redact_params(arguments)
        with tracer.start_as_current_span(f"mcp.{method}", context=parent_ctx) as span:
            span.set_attribute("mcp.method", method)
            if name:
                span.set_attribute("mcp.name", name)
            span.set_attribute("mcp.result_type", result_type)
            span.set_attribute("mcp.user_id", user_id)
            span.set_attribute("mcp.schema_hash", schema_hash)
            span.set_attribute("mcp.has_input_responses", has_input_responses)
            if state_handle:
                span.set_attribute("mcp.state_handle", state_handle)

            record = {
                "mcp_method": method,
                "mcp_name": name or "",
                "result_type": result_type,
                "user_id": user_id,
                "state_handle": state_handle or "",
                "schema_hash": schema_hash,
                "has_input_responses": has_input_responses,
                "arguments_redacted": safe_args,
            }
            record["sha256_digest"] = compute_audit_digest(record)
            return record
    ```

=== "Bicep"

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
        }
      }
    }

    resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
      parent: auditStorage
      name: 'default'
    }

    resource auditContainer 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
      parent: blobService
      name: 'mcp-audit-archive'
      properties: {
        publicAccess: 'None'
        immutableStorageWithVersioning: {
          enabled: true
        }
      }
    }

    resource immutabilityPolicy 'Microsoft.Storage/storageAccounts/blobServices/containers/immutabilityPolicies@2023-05-01' = {
      parent: auditContainer
      name: 'default'
      properties: {
        immutabilityPeriodSinceCreationInDays: retentionInDays
        allowProtectedAppendWrites: true
      }
    }
    ```

## Detect and respond

Use these Kusto queries in a workspace-based Application Insights or Log Analytics workspace to monitor tool usage, spot authorization failures, track Multi Round-Trip Requests, and detect volume anomalies. Each query documents its assumed custom dimension names in comments.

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
    // mcp_method, mcp_name, user_id, result_type, has_input_responses, state_handle
    AppTraces
    | where TimeGenerated > ago(24h)
    | extend
        McpMethod = tostring(Properties.mcp_method),
        TargetName = tostring(Properties.mcp_name),
        UserId = tostring(Properties.user_id),
        ResultType = tostring(Properties.result_type),
        HasInputResponses = tobool(Properties.has_input_responses),
        StateHandle = tostring(Properties.state_handle)
    | where ResultType == "input_required" or HasInputResponses == true
    | summarize
        RoundTrips = count(),
        InputRequiredEvents = countif(ResultType == "input_required"),
        RetryEvents = countif(HasInputResponses == true),
        FirstSeen = min(TimeGenerated),
        LastSeen = max(TimeGenerated)
        by OperationId, UserId, McpMethod, TargetName, StateHandle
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

1. Correlate the W3C trace `OperationId` (`traceparent`) across Application Insights, API Management gateway logs, Entra ID sign-in logs, and Microsoft Sentinel to list every tool call, resource read, and opaque state handle tied to the caller.
2. Revoke the compromised token or disable the affected Entra ID user, service principal, or Microsoft Entra Agent ID identity.
3. Verify audit log integrity by recomputing HMAC or SHA-256 digests against the immutable Azure Storage WORM archive.
4. Inspect virtual network flow logs and Traffic Analytics for the incident window to confirm whether data left the private network.
5. Update alert thresholds, redaction filters, and retention checks during a post-incident audit drill.

## Review checklist

These checks mirror the telemetry and logging controls in the [MCP implementation security review skill](../tools/security-review-skill.md).

- [ ] Emit structured logs for every tool invocation, resource read, and prompt fetch with caller identity (`MCP-01`), tool or resource name (`MCP-06`), `resultType`, and timestamp (`OWASP MCP08:2025`).
- [ ] Propagate W3C Trace Context (`traceparent`, `tracestate`) and W3C Baggage (`baggage`) from `_meta` when present instead of relying on removed protocol `session_id` fields (`MCP-02`, `OWASP MCP08:2025`).
- [ ] Log opaque state handles bound to the verified caller principal and log `Mcp-Name` task IDs for `tasks/get`, `tasks/update`, and `tasks/cancel` when the Tasks extension is enabled (`MCP-02`, `MCP-06`, `MCP-10`).
- [ ] Log Multi Round-Trip Request `InputRequiredResult` and `inputResponses` round-trips without recording secrets or form-mode credentials (`MCP-09`).
- [ ] Redact or mask secrets, bearer tokens, and PII before logs leave the MCP server, and set API Management response payload logging to zero bytes for MCP endpoints (`MCP-01`, `OWASP MCP08:2025`).
- [ ] Forward MCP server, gateway, identity, and network flow logs to a centralized Log Analytics workspace and Microsoft Sentinel, with Microsoft Defender XDR alert correlation enabled (`OWASP MCP08:2025`).
- [ ] Export audit logs to append-only Azure Storage with WORM immutability, verify integrity with HMAC or SHA-256 hashing, and enforce least-privilege RBAC with dual authorization for deletion (`OWASP MCP08:2025`).
- [ ] Maintain behavioral baselines, alert rules for off-hours spikes and authorization failures, compliance-aligned retention, and periodic tamper-detection drills (`OWASP MCP08:2025`).

## Try it hands-on

<!-- guide:hands-on -->

## Next steps

<!-- guide:next-steps -->

