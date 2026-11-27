---
summary: "Production lessons on tool curation, staged rollouts, audit trails, adversarial testing, versioning, and network egress boundaries."
eyebrow: "Adoption · Operate"
icon: clipboard-check-outline
journey: operate
---

# Lessons on governance, telemetry, and testing

<!-- guide:journey -->

**Who this is for.** Platform engineers, security reviewers, and operations teams use this page to curate MCP tool catalogs, build audit pipelines, test for agent threats, and enforce egress boundaries.

## Curate tools intentionally

**Mistake.** Publishing every internal API endpoint as an MCP tool without reviewing data sensitivity, tool descriptions, or composition risks.

**Why it matters.** Agents invoke tools that are not production-ready, misread vague descriptions, or chain low-risk tools such as `list_all_users` and `export_data` into high-risk actions.

**Azure approach.** Register approved MCP servers in [[cap:api-center-mcp-registry]] and run every proposed tool through a seven-step review:

1. Propose the tool with explicit input and output schemas.
2. Threat-model trust boundaries and tool-chaining risks.
3. Review the tool description for clarity and ambiguity.
4. Classify the sensitivity of the underlying data.
5. Run adversarial prompt tests against the tool.
6. Approve the tool, register its MCP server in [[svc:api-center]], and record ownership metadata for each tool.
7. Monitor production invocations and remove unused tools every quarter.

Record the review result as catalog metadata:

```yaml
tool:
  name: get_customer_details
  version: 1.2.0
  sensitivity: Confidential
  requires_approval: false
  allowed_roles:
    - sales.read
    - support.read
  description: "Retrieves customer details by ID. Returns name, email, and account status."
  approved_by: "security-team@contoso.com"
  approved_date: "2026-11-26"
  review_frequency: "Quarterly"
```

Hide experimental or internal-only tools from default discovery so agents see only tools they have permission to invoke.

## Start small and expand gradually

**Mistake.** Exposing 50 or more REST endpoints as MCP tools in week one before validating monitoring and governance.

**Why it matters.** Large tool sets widen the impact of a compromise, degrade model tool selection, and leave no baseline for anomaly detection.

**Azure approach.** Roll out MCP servers in stages across development, staging, and production. Start with 3 to 5 read-only tools and monitor telemetry in [[svc:app-insights]] for 2 to 4 weeks. Expand read coverage once controls hold, and add write tools in weeks 9 to 12 only behind human approval workflows. Enforce deployment gates with [[cap:azure-policy-deny]] and [[cap:azure-policy-foundry-mcp-tools]].

## Make audit trails first-class

**Mistake.** Deploying MCP servers without logging which agent and user invoked each tool, which parameters they sent, and what outcome the tool returned.

**Why it matters.** Without structured telemetry, you cannot detect abuse, troubleshoot failures, or produce compliance evidence for GDPR, HIPAA, SOC 2, or ISO 27001.

**Azure approach.** Emit structured traces to [[svc:app-insights]], centralize them in [[svc:log-analytics]], build operational dashboards in [[svc:azure-monitor]], and create threat detection rules in [[svc:sentinel]].

!!! spec "Changed in 2026-07-28"

    Model Context Protocol (MCP) specification 2026-07-28 removes protocol sessions and `Mcp-Session-Id`. Log a correlation ID and any application-issued opaque state handle instead of a protocol session ID. See [What's new](../../whats-new.md).

Log each tool call as a structured record:

```json
{
  "timestamp": "2026-11-26T10:30:00Z",
  "correlation_id": "abc-123-def-456",
  "agent_id": "sales-copilot-01",
  "user_id": "00000000-0000-0000-0000-000000000001",
  "user_upn": "alice@contoso.com",
  "user_roles": ["sales.read"],
  "mcp_method": "tools/call",
  "mcp_name": "get_customer_details",
  "tool_version": "1.2.0",
  "arguments_redacted": {
    "customer_id": "12345"
  },
  "http_status": 200,
  "jsonrpc_error_code": null,
  "is_error": false,
  "response_size_bytes": 2048,
  "duration_ms": 145,
  "state_handle": "handle-789",
  "previous_tools": ["search_customers", "get_customer_details"],
  "prompt_hash": "sha256-placeholder",
  "filtered": false,
  "approval_required": false
}
```

Never log full prompt text, raw PII from tool responses, or credentials. Hash or redact sensitive inputs, and route high-sensitivity tool records to a restricted audit workspace.

The example record reuses core field names from [[risk:MCP08]] and adds operational fields such as `is_error`. Query workspace-based [[svc:app-insights]] `AppTraces` records in [[svc:log-analytics]] with the shared custom dimensions:

=== "Unusual export volume"

    ```kql
    // Assumes AppTraces custom dimensions: mcp_method, mcp_name, user_id
    AppTraces
    | where TimeGenerated > ago(1h)
    | extend
        McpMethod = tostring(Properties.mcp_method),
        ToolName = tostring(Properties.mcp_name),
        UserId = tostring(Properties.user_id)
    | where McpMethod == "tools/call" and ToolName == "export_customer_data"
    | summarize Count = count() by UserId
    | where Count > 10
    | project UserId, Count, AlertMessage = "Unusual export activity"
    ```

=== "Authorization failures"

    ```kql
    // Assumes AppTraces custom dimensions: mcp_name, user_id, http_status, jsonrpc_error_code
    AppTraces
    | where TimeGenerated > ago(24h)
    | extend
        ToolName = tostring(Properties.mcp_name),
        UserId = tostring(Properties.user_id),
        HttpStatus = toint(Properties.http_status),
        JsonRpcError = toint(Properties.jsonrpc_error_code)
    | where HttpStatus in (401, 403) or JsonRpcError == -32020
    | summarize FailedAttempts = count() by UserId, ToolName
    | order by FailedAttempts desc
    ```

=== "Tool adoption"

    ```kql
    // Assumes AppTraces custom dimensions: mcp_method, mcp_name
    AppTraces
    | where TimeGenerated > ago(7d)
    | extend
        McpMethod = tostring(Properties.mcp_method),
        ToolName = tostring(Properties.mcp_name)
    | where McpMethod == "tools/call" and isnotempty(ToolName)
    | summarize Invocations = count() by ToolName
    | order by Invocations desc
    ```

Configure [[svc:sentinel]] alerts for five high-signal conditions:

- A single user invokes tools more than 100 times per hour.
- Authorization fails more than 5 times per hour for one caller.
- A caller invokes a restricted tool outside business hours.
- A tool exports more than 10 MB of data.
- A caller invokes a tool that is missing from the approved catalog.

## Test for MCP-specific threats

**Mistake.** Running only functional tests and skipping threat modeling, penetration testing, and adversarial prompt validation.

**Why it matters.** Functional tests do not expose indirect prompt injection, poisoned tool descriptions, parameter manipulation, or unauthorized tool chaining.

**Azure approach.** Include MCP servers in your application security and red-team programs:

- **Threat modeling.** Map trust boundaries between agents, MCP servers, and backends before deployment.
- **Adversarial testing.** Test hidden instruction overrides, unauthorized admin tool requests, secret exfiltration attempts, multi-tool chaining, and SQL or command injection payloads in tool arguments.
- **Continuous integration and delivery scanning.** Run static code analysis, secret scanning, and dependency scanning on every build. See [[risk:MCP04]] for supply-chain controls. Scan Azure Container Registry images with [[cap:defender-containers-vulnerability-assessment]] and scan infrastructure templates with [[cap:defender-devops-iac-scanning]].
- **Continuous red teaming.** Re-run adversarial suites on every new tool release and run quarterly MCP red-team exercises.

Verify eight threat classes before production launch: prompt injection, command injection, tool poisoning, privilege escalation, authorization bypass, token leakage in logs or errors, external data exfiltration, and rate-limit evasion.

## Version servers like APIs

**Mistake.** Deploying container images with floating `latest` tags or changing tool schemas without a deprecation path.

**Why it matters.** Unannounced schema changes break connected agents and leave no clean rollback path when a release introduces a security regression.

**Azure approach.** Tag images with semantic versions such as `crm-mcp:1.2.0` and pin production deployments by `@sha256:...` image digest. Shift traffic gradually between active revisions with [[cap:container-apps-traffic-splitting]], and publish version histories and deprecation notices in [[svc:api-center]]. Increment major versions for breaking changes, minor versions for new tools or optional parameters, and patch versions for bug fixes.

## Enforce strict network boundaries

**Mistake.** Allowing MCP servers unrestricted outbound internet access.

**Why it matters.** A compromised MCP server, poisoned tool, or prompt injection can exfiltrate data to attacker-controlled hosts or open command-and-control channels.

**Azure approach.** Deploy MCP servers inside a [[svc:virtual-network]] with strict network security group rules. Route Azure data access over [[svc:private-link]], and default-deny all other egress through [[cap:azure-firewall-fqdn]]. Allowlist only the exact fully qualified domain names of required external endpoints, such as `login.microsoftonline.com`, and keep database traffic off public endpoints by using private endpoints. Send Azure Firewall denied-egress logs to [[svc:log-analytics]], capture network traffic with [[cap:virtual-network-flow-logs]], and alert on unexpected outbound destinations.

## Operations checklist

Verify these operational controls before production rollout:

- [ ] Review and register every production tool in [[svc:api-center]] with owner, sensitivity, and quarterly review metadata.
- [ ] Log structured tool invocations with correlation IDs and verified user claims to [[svc:log-analytics]] without recording secrets or raw PII.
- [ ] Run adversarial prompt, injection, and tool-chaining tests before releasing new or updated tools.
- [ ] Pin all MCP server container images by `@sha256:...` digest.
- [ ] Enforce default-deny outbound traffic with [[svc:azure-firewall]] FQDN allowlists and [[svc:private-link]].

## Related risks and next steps

Related risks: [[risk:MCP02]] [[risk:MCP03]] [[risk:MCP04]] [[risk:MCP06]] [[risk:MCP08]] [[risk:MCP09]]

Return to the [Enterprise patterns overview](../enterprise-patterns.md), or continue to [Extensions governance](../extensions-governance.md).
